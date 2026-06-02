#!/usr/bin/env python3
"""
Babata SuperOCR — PaddleOCR engine (printed Chinese documents).
Fixes protobuf compatibility issue with PaddlePaddle 2.6.x + protobuf >=4.x
by setting PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python.
"""
import os, sys, json

# Fix protobuf compatibility issue before importing paddle
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"

import logging
logging.disable(logging.WARNING)

def ocr_paddle(image_path, use_angle_cls=True, lang='ch', show_log=False):
    """Run PaddleOCR on an image file.

    Args:
        image_path: Path to image file (jpg/png/bmp etc.)
        use_angle_cls: Enable text orientation classification
        lang: Language ('ch', 'en', 'chinese_cht', 'japan', 'korean' etc.)
        show_log: Show PaddleOCR logs

    Returns:
        list of (text, confidence) tuples, sorted top-to-bottom then left-to-right
    """
    from paddleocr import PaddleOCR

    ocr = PaddleOCR(use_angle_cls=use_angle_cls, lang=lang, show_log=show_log)
    result = ocr.ocr(image_path, cls=use_angle_cls)

    lines = []
    if result and result[0]:
        for line in result:
            for box, (text, score) in line:
                lines.append((text, score))

    return lines


def main():
    if len(sys.argv) < 2:
        print("Usage: python ocr_paddle.py <image_path> [--json]", file=sys.stderr)
        sys.exit(1)

    image_path = sys.argv[1]
    output_json = "--json" in sys.argv

    if not os.path.isfile(image_path):
        print(f"Error: file not found: {image_path}", file=sys.stderr)
        sys.exit(1)

    try:
        results = ocr_paddle(image_path)

        if output_json:
            print(json.dumps([{"text": t, "score": round(s, 4)} for t, s in results],
                           ensure_ascii=False, indent=2))
        else:
            for text, score in results:
                print(f"[{score:.2f}]\t{text}")

    except Exception as e:
        print(f"PaddleOCR failed: {e}", file=sys.stderr)
        print("Falling back suggestion: use ocr_rapid.py instead", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
