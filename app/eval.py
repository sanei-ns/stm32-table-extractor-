from app.detect import TableRegion, Cell
from shapely.geometry import box
from typing import List, Tuple
from app.utils import normalize_bbox_pdf_to_image
import pdfplumber

def iou_bbox(a: Tuple[float,float,float,float], b: Tuple[float,float,float,float]) -> float:
    A = box(a[0], a[1], a[2], a[3])
    B = box(b[0], b[1], b[2], b[3])
    inter = A.intersection(B).area
    uni = A.union(B).area
    return inter/uni if uni>0 else 0.0

def load_ground_truth(path: str) -> List[TableRegion]:
    import json
    from app.detect import TableRegion, Cell
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    gt = []
    for it in data:
        cells = [Cell(text=c['text'], bbox=tuple(c['bbox']), page=it['page']) for c in it['cells']]
        gt.append(TableRegion(page=it['page'], bbox=tuple(it['bbox']), cells=cells, metadata=it.get('metadata', {})))
    return gt

def convert_gt_to_image_coords(gt_regions: List[TableRegion], pdf_path: str) -> List[TableRegion]:
    """
    Convert ground truth PDF bboxes to image coordinates using pdfplumber page height.
    The function returns new TableRegion objects whose bboxes and cell bboxes are
    in image coordinate system (top-left origin), so they can be compared to OCR outputs.
    """
    import copy
    out = []
    with pdfplumber.open(pdf_path) as doc:
        for g in gt_regions:
            pg = doc.pages[g.page - 1]  # pdfplumber pages are 0-indexed
            h = pg.height
            # normalize table bbox
            tb = normalize_bbox_pdf_to_image(g.bbox, h)
            # normalize each cell
            cells = []
            for c in g.cells:
                cb = normalize_bbox_pdf_to_image(c.bbox, h)
                cells.append(Cell(text=c.text, bbox=cb, page=c.page))
            out.append(TableRegion(page=g.page, bbox=tb, cells=cells, metadata=g.metadata))
    return out

def evaluate(predicted: List[TableRegion], ground_truth: List[TableRegion], pdf_path: str, iou_thresh=0.5):
    # convert ground truth to image coordinates so both are comparable
    gt_img = convert_gt_to_image_coords(ground_truth, pdf_path)
    matched = set()
    tp = 0
    for i, p in enumerate(predicted):
        best = 0.0
        best_j = -1
        for j, g in enumerate(gt_img):
            if p.page != g.page:
                continue
            val = iou_bbox(p.bbox, g.bbox)
            if val > best:
                best = val
                best_j = j
        if best >= iou_thresh:
            tp += 1
            matched.add(best_j)
    fp = len(predicted) - tp
    fn = len(gt_img) - len(matched)
    prec = tp/(tp+fp) if (tp+fp)>0 else 0.0
    rec = tp/(tp+fn) if (tp+fn)>0 else 0.0
    f1 = 2*prec*rec/(prec+rec) if (prec+rec)>0 else 0.0
    return {"precision": prec, "recall": rec, "f1": f1, "tp": tp, "fp": fp, "fn": fn}
