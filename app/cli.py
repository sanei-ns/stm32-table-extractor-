import argparse
from app import config
from app.utils import ensure_dir,  normalize_bbox_pdf_to_image, normalize_camelot_bbox_to_image
from app.parse import reconstruct_table_df
from app.ocr import ocr_image_to_cells
from app.detect import TableRegion, Cell
from app.eval import load_ground_truth, evaluate, convert_gt_to_image_coords
import pdfplumber
from PIL import Image
import camelot
import os

def camelot_extract(pdf_path: str, pages: str = '1-1'):
    """Run Camelot and return list of TableRegion (bbox in PDF coords)."""
    regions = []
    try:
        tables = camelot.read_pdf(pdf_path, pages=pages, flavor='lattice')
        print(f"Number of tables extracted with camelot: {len(tables)}")
        for t in tables:
            page = int(t.page)
            try:
                bbox = t._bbox  # (x1,y1,x2,y2) left,top,right,bottom in PDF coords
            except Exception:
                bbox = (0,0,0,0)
            # build cells from t.df if available
            cells = []
            df = t.df
            rows = df.values.tolist()
            # approximate cell positions: we cannot recover exact bbox easily from camelot
            for r in rows:
                for c in r:
                    if str(c).strip():
                        cells.append(Cell(text=str(c).strip(), bbox=bbox, page=page))
            regions.append(TableRegion(page=page, bbox=bbox, cells=cells, metadata={'source':'camelot'}))
    except Exception as e:
        print("Camelot error:", e)
    return regions

def ocr_extract_by_page(pdf_path: str, pages_to_process: str):
    """
    Run OCR per specified pages (e.g., '17-21' or '17,18,21')
    Returns TableRegion with bbox equal full page in image coords and cells extracted.
    """
    results = []
    page_nums = []
    # parse pages_to_process
    if '-' in pages_to_process:
        a,b = pages_to_process.split('-',1)
        page_nums = list(range(int(a), int(b)+1))
    else:
        page_nums = [int(x) for x in pages_to_process.split(',') if x.strip()]
    with pdfplumber.open(pdf_path) as doc:
        for p in page_nums:
            pg = doc.pages[p-1]
            pil = pg.to_image(resolution=300).original
            cells = ocr_image_to_cells(pil, p)
            # table bbox: full page in image coords
            page_h = pil.size[1]
            page_w = pil.size[0]
            table_bbox = (0, 0, page_w, page_h)   # image coords (top-left origin)
            cell_objs = [Cell(text=c.text, bbox=c.bbox, page=p) for c in cells]
            results.append(TableRegion(page=p, bbox=table_bbox, cells=cell_objs, metadata={'source':'ocr_fullpage'}))
    return results

def extract_and_export(pdf_path: str, out_dir: str, pages: str):
    ensure_dir(out_dir)
    # 1) Camelot on pages (maybe fails) -> restrict pages param
    camelot_regions = camelot_extract(pdf_path, pages=pages)
    if camelot_regions:
        print(f"Camelot found {len(camelot_regions)} table regions.")
    else:
        print("Camelot did not find tables or failed; falling back to OCR on specified pages.")
    # 2) OCR fallback for pages requested
    ocr_regions = ocr_extract_by_page(pdf_path, pages)
    print(f"OCR produced {len(ocr_regions)} page-level regions.")
    # Save outputs: CSV/JSON for OCR-derived tables (reconstructed)
    import pandas as pd, json
    idx = 0
    for r in ocr_regions:
        df = reconstruct_table_df(r.cells)
        csv_path = os.path.join(out_dir, f"table_page{r.page}_ocr_{idx}.csv")
        json_path = os.path.join(out_dir, f"table_page{r.page}_ocr_{idx}.json")
        df.to_csv(csv_path, index=False, header=False)
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump({'page': r.page, 'bbox': r.bbox, 'cells': [ {'text':c.text, 'bbox':c.bbox} for c in r.cells]}, f, ensure_ascii=False, indent=2)
        idx += 1
    # combine predicted regions (convert camelot pdf bboxes -> image coords using pdfplumber)
    predicted = []
    with pdfplumber.open(pdf_path) as doc:
        for r in camelot_regions:
            pg = doc.pages[r.page - 1]
            page_h = pg.height

            # Camelot bbox = (x1, y1, x2, y2) where origin is bottom-left but y1>y2
            x0, y_top, x1, y_bottom = r.bbox

            # Convert to image coordinates (top-left origin)
            # Invert Y relative to page height
            y0_img = page_h - y_top     # top of table
            y1_img = page_h - y_bottom  # bottom of table

            # Construct normalized bbox
            bbox_img = normalize_camelot_bbox_to_image(r.bbox, page_h)
            predicted.append(TableRegion(page=r.page, bbox=bbox_img, cells=r.cells, metadata=r.metadata))
    # append OCR derived regions (already in image coords)
    predicted.extend(ocr_regions)
    return predicted

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["extract", "eval"], help="action")
    parser.add_argument("--pdf", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--pages", default="17-21")
    parser.add_argument("--gt", default="/workspace/data/ground_truth.json")
    parser.add_argument("--iou", type=float, default=0.5)
    args = parser.parse_args()
    pdf = args.pdf or config.PDF_PATH
    out = args.out or config.OUTPUT_DIR
    pages = args.pages
    if args.command == "extract":
        predicted = extract_and_export(pdf, out, pages)
        print(f"Extraction done: {len(predicted)} predicted regions.")
        # store predicted summary
        import json, os
        out_path = os.path.join(out, "predicted_summary.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump([{'page': p.page, 'bbox': p.bbox, 'metadata': p.metadata} for p in predicted], f, indent=2)
        print("Saved predicted summary to", out_path)
    elif args.command == "eval":
        predicted = extract_and_export(pdf, out, pages)
        gt = load_ground_truth(args.gt)
        metrics = evaluate(predicted, gt, pdf, iou_thresh=args.iou)
        print("Evaluation metrics:", metrics)

if __name__ == "__main__":
    main()
