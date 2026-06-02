#!/usr/bin/env python3
"""
Babata SuperOCR — Batch processing with auto-engine routing.
Tries PaddleOCR first, falls back to RapidOCR on failure.
"""
import os, sys, json, glob

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def auto_ocr(image_path):
    """Auto-route OCR: PaddleOCR primary → RapidOCR fallback."""
    sys.path.insert(0, os.path.join(SKILL_DIR, 'scripts'))

    # Try PaddleOCR first
    from ocr_paddle import ocr_paddle
    try:
        results = ocr_paddle(image_path)
        if results:
            return results, "paddle"
    except Exception:
        pass

    # Fallback to RapidOCR
    from ocr_rapid import ocr_rapid
    try:
        results = ocr_rapid(image_path)
        if results:
            return results, "rapid"
    except Exception:
        pass

    return [], "none"


def main():
    if len(sys.argv) < 2:
        print("Usage: python ocr_batch.py <image_dir_or_file> [--json] [--recursive]", file=sys.stderr)
        sys.exit(1)

    target = sys.argv[1]
    output_json = "--json" in sys.argv
    recursive = "--recursive" in sys.argv

    # Collect files
    files = []
    if os.path.isfile(target):
        files.append(target)
    elif os.path.isdir(target):
        pattern = "**/*" if recursive else "*"
        for ext in ['png', 'jpg', 'jpeg', 'bmp', 'tiff', 'webp']:
            files.extend(glob.glob(os.path.join(target, pattern + f".{ext}"), recursive=recursive))
            files.extend(glob.glob(os.path.join(target, pattern + f".{ext.upper()}"), recursive=recursive))

    if not files:
        print(f"No image files found: {target}", file=sys.stderr)
        sys.exit(1)

    files.sort()
    results = {}

    for fpath in files:
        engine = "none"
        lines = []
        try:
            lines, engine = auto_ocr(fpath)
        except Exception as e:
            lines = []
            engine = f"error: {e}"

        results[os.path.basename(fpath)] = {
            "engine": engine,
            "lines": [{"text": t, "score": round(s, 4)} for t, s in lines],
        }

    if output_json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for fname, data in results.items():
            print(f"\n{'='*60}")
            print(f"{fname} — engine: {data['engine']} | {len(data['lines'])} lines")
            print(f"{'='*60}")
            for item in data['lines']:
                print(f"[{item['score']:.2f}]\t{item['text']}")


if __name__ == "__main__":
    main()
