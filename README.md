# STM32 Table Extraction (Dockerized)

This project extracts tables (including nested/hierarchical tables) from STM32 datasheet PDFs.
It provides Camelot-based extraction + OCR fallback, an evaluation utility that normalizes PDF and image coordinates, and Docker Compose orchestration.

## Quick start (Docker)
1. Place your `STM32_datasheet_chunk1.pdf` in `./data/`.
2. Optionally update `data/ground_truth.json` to match pages 17-21.
3. Build and run:

```bash
make build
make up
# or
docker-compose up --build app
