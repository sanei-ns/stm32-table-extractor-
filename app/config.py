import os

PDF_PATH = os.environ.get("PDF_PATH", "/workspace/data/STM32_datasheet_chunk1.pdf")
OUTPUT_DIR = os.environ.get("OUTPUT_DIR", "/workspace/output")
IOU_THRESHOLD = float(os.environ.get("IOU_THRESHOLD", "0.5"))
