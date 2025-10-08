import os
from typing import Tuple

def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)

def normalize_bbox_pdf_to_image(bbox_pdf: Tuple[float, float, float, float], page_height: float) -> Tuple[float, float, float, float]:
    """
    Convert PDF bbox (x0, y0, x1, y1) where origin is bottom-left to
    image coordinates (x0, y_top, x1, y_bottom) where origin is top-left.
    page_height must be the PDF page height in same units.
    """
    x0, y0, x1, y1 = bbox_pdf
    # pdf y0 is bottom-left; for image: y_image_top = page_height - y1
    return (x0, page_height - y1, x1, page_height - y0)
