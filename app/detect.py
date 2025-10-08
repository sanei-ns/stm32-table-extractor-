from dataclasses import dataclass
from typing import Tuple, List, Any

@dataclass
class Cell:
    text: str
    bbox: Tuple[float, float, float, float]  # coordinate system depends on source
    page: int

@dataclass
class TableRegion:
    page: int
    bbox: Tuple[float, float, float, float]
    cells: List[Cell]
    metadata: dict
