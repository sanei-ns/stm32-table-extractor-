import pandas as pd
from typing import List
from app.detect import Cell
from collections import defaultdict

def group_cells_into_rows(cells: List[Cell], y_tol: float = 8.0):
    """Group OCR cells into rows by vertical proximity (pixel coordinates top-left origin)."""
    if not cells:
        return []
    annot = [(c, (c.bbox[1] + c.bbox[3]) / 2.0) for c in cells]
    annot.sort(key=lambda x: x[1])
    rows = []
    current = [annot[0][0]]
    cur_y = annot[0][1]
    for c, cy in annot[1:]:
        if abs(cy - cur_y) <= y_tol:
            current.append(c)
            cur_y = (cur_y * (len(current) - 1) + cy) / len(current)
        else:
            rows.append(sorted(current, key=lambda z: z.bbox[0]))
            current = [c]
            cur_y = cy
    rows.append(sorted(current, key=lambda z: z.bbox[0]))
    return rows

def reconstruct_table_df(cells: List[Cell]):
    rows = group_cells_into_rows(cells)
    table = []
    for r in rows:
        table.append([c.text for c in r])
    max_cols = max((len(r) for r in table), default=0)
    norm = [r + [''] * (max_cols - len(r)) for r in table]
    return pd.DataFrame(norm)
