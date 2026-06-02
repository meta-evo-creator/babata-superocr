#!/usr/bin/env python3
"""
Babata SuperOCR — RapidOCR engine (handwriting/lightweight/fallback).
No GPU required, fast startup, good for quick OCR and handwriting.
"""
import os, sys, json

def ocr_rapid(image_path):
    """Run RapidOCR on an image file.

    Args:
        image_path: Path to image file

    Returns:
        list of (text, confidence) tuples, sorted top-to-bottom then left-to-right
    """
    from rapidocr_onnxruntime import RapidOCR

    engine = RapidOCR()
    result, elapse = engine(image_path)

    lines = []
    if result:
        for box, text, score in result:
            lines.append((text, score))

    return lines


def main():
    if len(sys.argv) < 2:
        print("Usage: python ocr_rapid.py <image_path> [--json]", file=sys.stderr)
        sys.exit(1)

    image_path = sys.argv[1]
    output_json = "--json" in sys.argv

    if not os.path.isfile(image_path):
        print(f"Error: file not found: {image_path}", file=sys.stderr)
        sys.exit(1)

    try:
        results = ocr_rapid(image_path)

        if output_json:
            print(json.dumps([{"text": t, "score": round(s, 4)} for t, s in results],
                           ensure_ascii=False, indent=2))
        else:
            for text, score in results:
                print(f"[{score:.2f}]\t{text}")

    except Exception as e:
        print(f"RapidOCR failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
