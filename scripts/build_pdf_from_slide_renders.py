#!/usr/bin/env python3
"""Create the submitted PDF deck from rendered slide PNGs."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
SLIDE_DIR = ROOT / "tmp" / "presentations" / "redrob_ranker" / "qa"
OUTPUT_PDF = ROOT / "outputs" / "redrob_ranker_approach.pdf"
SLIDE_SIZE = (1280, 720)


def main() -> None:
    slides = sorted(SLIDE_DIR.glob("slide-*.png"))
    if not slides:
        raise SystemExit(f"No rendered slide PNGs found in {SLIDE_DIR}")

    OUTPUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(OUTPUT_PDF), pagesize=SLIDE_SIZE)
    for slide_path in slides:
        pdf.drawImage(ImageReader(str(slide_path)), 0, 0, width=SLIDE_SIZE[0], height=SLIDE_SIZE[1])
        pdf.showPage()
    pdf.save()
    print(OUTPUT_PDF)


if __name__ == "__main__":
    main()
