#!/usr/bin/env python3
"""
Babata SuperOCR — Accuracy benchmark.
Compares PaddleOCR vs RapidOCR on the same images, records accuracy and timing.
"""
import os, sys, json, time, glob

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def time_ocr(engine_fn, image_path):
    """Time an OCR run."""
    start = time.time()
    text_lines = engine_fn(image_path)
    elapsed = time.time() - start
    return text_lines, elapsed


def main():
    if len(sys.argv) < 2:
        print("Usage: python ocr_benchmark.py <image_dir_or_file> [--json]", file=sys.stderr)
        sys.exit(1)

    target = sys.argv[1]
    output_json = "--json" in sys.argv

    # import engines
    sys.path.insert(0, os.path.join(SKILL_DIR, 'scripts'))
    from ocr_paddle import ocr_paddle
    from ocr_rapid import ocr_rapid

    # collect files
    files = []
    if os.path.isfile(target):
        files.append(target)
    elif os.path.isdir(target):
        for ext in ['png', 'jpg', 'jpeg', 'bmp', 'tiff', 'webp']:
            files.extend(glob.glob(os.path.join(target, f"*.{ext}")))
            files.extend(glob.glob(os.path.join(target, f"*.{ext.upper()}")))

    files.sort()
    if not files:
        print(f"No image files found: {target}", file=sys.stderr)
        sys.exit(1)

    benchmarks = []

    for fpath in files:
        fname = os.path.basename(fpath)
        size = os.path.getsize(fpath)

        entry = {"file": fname, "size_bytes": size}

        # PaddleOCR
        try:
            paddle_lines, paddle_time = time_ocr(ocr_paddle, fpath)
            entry["paddle"] = {
                "lines": len(paddle_lines),
                "time_s": round(paddle_time, 3),
                "avg_char_conf": round(sum(s for _, s in paddle_lines) / max(len(paddle_lines), 1), 4),
            }
        except Exception as e:
            entry["paddle"] = {"error": str(e)}

        # RapidOCR
        try:
            rapid_lines, rapid_time = time_ocr(ocr_rapid, fpath)
            entry["rapid"] = {
                "lines": len(rapid_lines),
                "time_s": round(rapid_time, 3),
                "avg_char_conf": round(sum(s for _, s in rapid_lines) / max(len(rapid_lines), 1), 4),
            }
        except Exception as e:
            entry["rapid"] = {"error": str(e)}

        benchmarks.append(entry)

        # Print per-file
        if not output_json:
            p = entry.get("paddle", {})
            r = entry.get("rapid", {})
            paddle_time = p.get("time_s", "ERR")
            rapid_time = r.get("time_s", "ERR")
            paddle_conf = p.get("avg_char_conf", "?")
            rapid_conf = r.get("avg_char_conf", "?")
            paddle_lines = p.get("lines", "?")
            rapid_lines = r.get("lines", "?")
            print(f"{fname:40s} | Paddle: {paddle_lines:3d}lines {paddle_time:>6.2f}s conf={paddle_conf} | Rapid: {rapid_lines:3d}lines {rapid_time:>6.2f}s conf={rapid_conf}")

    if output_json:
        print(json.dumps(benchmarks, ensure_ascii=False, indent=2))

    # Summary
    if not output_json:
        total_paddle_time = sum(b["paddle"]["time_s"] for b in benchmarks if "time_s" in b.get("paddle", {}))
        total_rapid_time = sum(b["rapid"]["time_s"] for b in benchmarks if "time_s" in b.get("rapid", {}))
        n_paddle = sum(1 for b in benchmarks if "time_s" in b.get("paddle", {}))
        n_rapid = sum(1 for b in benchmarks if "time_s" in b.get("rapid", {}))
        print(f"\n{'='*60}")
        print(f"Summary: {len(files)} files")
        if n_paddle:
            print(f"PaddleOCR: avg {total_paddle_time/n_paddle:.2f}s/file ({n_paddle} files)")
        if n_rapid:
            print(f"RapidOCR:  avg {total_rapid_time/n_rapid:.2f}s/file ({n_rapid} files)")


if __name__ == "__main__":
    main()
