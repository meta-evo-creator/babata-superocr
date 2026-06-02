#!/usr/bin/env python3
"""
Babata SuperOCR v2.0 — Unified CLI entry point.

Dual-engine OCR (PaddleOCR + RapidOCR) with auto-routing, PDF support,
Windows clipboard screenshot, batch processing, and optional IMA upload.

Usage:
    python ocr.py <image> [--engine auto|paddle|rapid] [--json]
    python ocr.py --clipboard [--engine auto|paddle|rapid]
    python ocr.py <pdf-file> [--engine rapid]          # PDF → OCR all pages
    python ocr.py <folder> [--recursive] [--engine auto]
    python ocr.py <image> --ima                        # OCR + upload to IMA
"""
import os, sys, json, argparse, glob, tempfile, subprocess
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SKILL_DIR.parent


def detect_engine():
    """Detect which OCR engines are available."""
    engines = {"rapid": False, "paddle": False}
    try:
        from rapidocr_onnxruntime import RapidOCR
        engines["rapid"] = True
    except ImportError:
        pass
    try:
        # PaddleOCR needs protobuf workaround
        os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")
        from paddleocr import PaddleOCR
        engines["paddle"] = True
    except ImportError:
        pass
    return engines


def run_rapid(image_path):
    """Run RapidOCR, return list of (text, score)."""
    from rapidocr_onnxruntime import RapidOCR
    engine = RapidOCR()
    result, _ = engine(image_path)
    if not result:
        return []
    return [(text, score) for box, text, score in result]


def run_paddle(image_path):
    """Run PaddleOCR, return list of (text, score)."""
    os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")
    from paddleocr import PaddleOCR
    ocr = PaddleOCR(use_angle_cls=True, lang='ch', show_log=False)
    result = ocr.ocr(image_path, cls=True)
    lines = []
    if result and result[0]:
        for line_entry in result:
            if line_entry:
                for box, (text, score) in line_entry:
                    lines.append((text, score))
    return lines


def ocr_image(image_path, engine="auto"):
    """OCR a single image, auto-routing engines."""
    available = detect_engine()

    if engine == "auto" or engine == "paddle":
        if available.get("paddle"):
            try:
                res = run_paddle(image_path)
                if res:
                    return res, "paddle"
            except Exception:
                pass

    if engine == "auto" or engine == "rapid":
        if available.get("rapid"):
            try:
                res = run_rapid(image_path)
                if res:
                    return res, "rapid"
            except Exception:
                pass

    if engine == "paddle" and available.get("paddle"):
        res = run_paddle(image_path)
        return res, "paddle"
    if engine == "rapid" and available.get("rapid"):
        res = run_rapid(image_path)
        return res, "rapid"

    msg = f"No OCR engine available. Install: pip install rapidocr-onnxruntime"
    if not any(available.values()):
        raise RuntimeError(msg)
    raise RuntimeError(f"Engine '{engine}' not available. Available: {[k for k,v in available.items() if v]}")


def ocr_pdf(pdf_path, engine="rapid"):
    """Convert PDF pages to images, OCR each page."""
    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise RuntimeError("PDF support requires PyMuPDF: pip install pymupdf")

    doc = fitz.open(pdf_path)
    all_results = {}
    with tempfile.TemporaryDirectory(prefix="babata_ocr_") as tmpdir:
        for page_num in range(len(doc)):
            page = doc[page_num]
            pix = page.get_pixmap(dpi=300)
            img_path = os.path.join(tmpdir, f"page_{page_num+1:04d}.png")
            pix.save(img_path)
            lines, used_engine = ocr_image(img_path, engine=engine)
            all_results[f"page_{page_num+1}"] = {
                "engine": used_engine,
                "lines": [{"text": t, "score": round(s, 4)} for t, s in lines],
            }
    doc.close()
    return all_results


def clipboard_screenshot():
    """Capture clipboard image on Windows."""
    try:
        from PIL import ImageGrab
    except ImportError:
        raise RuntimeError("Clipboard requires Pillow: pip install pillow")

    img = ImageGrab.grabclipboard()
    if img is None:
        raise RuntimeError("No image found in clipboard")

    tmpfile = os.path.join(tempfile.gettempdir(), "babata_clipboard.png")
    img.save(tmpfile)
    return tmpfile


def collect_image_files(target, recursive=False):
    """Collect image files from path."""
    files = []
    if os.path.isfile(target):
        return [target]
    elif os.path.isdir(target):
        pattern = "**/*" if recursive else "*"
        for ext in ['png', 'jpg', 'jpeg', 'bmp', 'tiff', 'tif', 'webp']:
            files.extend(glob.glob(os.path.join(target, pattern + f".{ext}"), recursive=recursive))
            files.extend(glob.glob(os.path.join(target, pattern + f".{ext.upper()}"), recursive=recursive))
        files.sort()
    return files


def output_text(lines, engine_used):
    """Format OCR output for terminal display."""
    parts = []
    for text, score in lines:
        icon = "[OK]" if score >= 0.95 else "[--]" if score >= 0.80 else "[!!]"
        parts.append(f"{icon} [{score:.2f}] {text}")
    return "\n".join(parts)


def output_markdown(lines, engine_used, source_name=""):
    """Format OCR output as Markdown."""
    header = f"> Babata OCR — Engine: `{engine_used}`"
    if source_name:
        header += f" | Source: `{source_name}`"
    body = "\n".join(f"- [{score:.2f}] {text}" for text, score in lines)
    return f"{header}\n\n{body}\n"


def ima_upload(file_path, kb_id=None):
    """Upload OCR results to IMA knowledge base."""
    skill_dir = os.environ.get("IMA_SKILL_DIR",
                               os.path.join(os.path.dirname(os.path.dirname(SKILL_DIR)), "ima-skill"))
    api_script = os.path.join(skill_dir, "ima_api.cjs")

    if not os.path.isfile(api_script):
        print("IMA upload requires ima-skill to be installed.", file=sys.stderr)
        return

    # Read file
    with open(file_path, 'rb') as f:
        content = f.read()

    # Use ima_api to upload
    import tempfile, json
    tmp = tempfile.NamedTemporaryFile(suffix='.md', delete=False, mode='wb')
    tmp.write(content)
    tmp_path = tmp.name
    tmp.close()

    # Upload via IMA API
    try:
        result = subprocess.run(
            ["node", api_script, "openapi/wiki/v1/import_urls",
             json.dumps({"urls": [f"file://{tmp_path}"], "knowledge_base_id": kb_id or ""}),
             json.dumps({})],
            capture_output=True, text=True, timeout=30
        )
        os.unlink(tmp_path)
        return result.stdout
    except Exception as e:
        os.unlink(tmp_path)
        raise


def main():
    parser = argparse.ArgumentParser(
        description="Babata SuperOCR v2.0 — Local OCR with auto-routing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s screenshot.png
  %(prog)s --clipboard
  %(prog)s document.pdf --engine rapid
  %(prog)s images/ --recursive --json
  %(prog)s scan.jpg --ima --kb-id <knowledge_base_id>
        """)
    parser.add_argument("target", nargs="?", help="Image/PDF file or directory")
    parser.add_argument("--engine", choices=["auto", "paddle", "rapid"], default="auto",
                        help="OCR engine (auto=paddle→rapid fallback)")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--markdown", action="store_true", help="Markdown output")
    parser.add_argument("--clipboard", action="store_true", help="OCR clipboard image")
    parser.add_argument("--recursive", action="store_true", help="Recursive directory scan")
    parser.add_argument("--ima", action="store_true", help="Upload results to IMA")
    parser.add_argument("--kb-id", help="IMA knowledge base ID (for --ima)")

    args = parser.parse_args()

    # Detect engines
    available = detect_engine()
    if not any(available.values()):
        print("No OCR engine found. Install one:", file=sys.stderr)
        print("  pip install rapidocr-onnxruntime     # lightweight", file=sys.stderr)
        print("  pip install paddlepaddle paddleocr   # high accuracy", file=sys.stderr)
        sys.exit(1)

    # Collect files
    files = []

    if args.clipboard:
        tmpfile = clipboard_screenshot()
        files.append(tmpfile)
        print(f"📋 Clipboard → {tmpfile}", file=sys.stderr)

    elif args.target:
        if args.target.lower().endswith('.pdf'):
            # PDF mode
            pdf_results = ocr_pdf(args.target, engine=args.engine)
            if args.json:
                print(json.dumps(pdf_results, ensure_ascii=False, indent=2))
            else:
                for page, data in pdf_results.items():
                    print(f"\n{'='*50}")
                    print(f"  {page} — engine: {data['engine']} | {len(data['lines'])} lines")
                    print(f"{'='*50}")
                    for item in data['lines']:
                        icon = "[OK]" if item['score'] >= 0.95 else "[--]"
                        print(f"  {icon} [{item['score']:.2f}] {item['text']}")
            return

        else:
            files = collect_image_files(args.target, recursive=args.recursive)
    else:
        parser.print_help()
        sys.exit(1)

    if not files:
        print("No images found.", file=sys.stderr)
        sys.exit(1)

    # OCR each file
    all_results = {}
    for fpath in files:
        try:
            lines, used_engine = ocr_image(fpath, engine=args.engine)
            all_results[os.path.basename(fpath)] = {
                "engine": used_engine,
                "lines": [{"text": t, "score": round(s, 4)} for t, s in lines],
            }
        except Exception as e:
            all_results[os.path.basename(fpath)] = {"error": str(e)}

    # Output
    if args.json:
        print(json.dumps(all_results if len(all_results) > 1 else
                         list(all_results.values())[0], ensure_ascii=False, indent=2))
    elif args.markdown:
        for fname, data in all_results.items():
            if "error" in data:
                print(f"❌ {fname}: {data['error']}")
            else:
                print(output_markdown(data["lines"], data["engine"], fname))
                print()
    else:
        for fname, data in all_results.items():
            if "error" in data:
                print(f"❌ {fname}: {data['error']}", file=sys.stderr)
            else:
                print(f"\n[FILE] {fname} — engine: {data['engine']} | {len(data['lines'])} lines")
                print("-" * 50)
                for item in data['lines']:
                    icon = "[OK]" if item['score'] >= 0.95 else "[--]" if item['score'] >= 0.80 else "[!!]"
                    print(f"  {icon} [{item['score']:.2f}] {item['text']}")


if __name__ == "__main__":
    main()
