from PIL import Image
import pytesseract
from typing import List, Tuple
from app.detect import Cell

def ocr_image_to_cells(image: Image.Image, page_number: int, lang: str = "eng") -> List[Cell]:
    """
    Returns list of Cell (text, bbox, page_number) with bbox in image pixel coordinates:
    (x0, y0_top, x1, y1_bottom)
    """
    data = pytesseract.image_to_data(image, lang=lang, output_type=pytesseract.Output.DICT)
    n = len(data['level'])
    cells = []
    for i in range(n):
        txt = data['text'][i].strip()
        if not txt:
            continue
        x = data['left'][i]; y = data['top'][i]; w = data['width'][i]; h = data['height'][i]
        bbox = (x, y, x + w, y + h)
        cells.append(Cell(text=txt, bbox=bbox, page=page_number))
    return cells
