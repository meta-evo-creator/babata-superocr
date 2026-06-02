#!/usr/bin/env python3
"""
Babata SuperOCR — PDF OCR pipeline.
Extracts pages as high-DPI images, OCRs each page, outputs combined text.
"""
import os, sys, json, tempfile


def ocr_pdf(pdf_path, engine="rapid", dpi=300):
    """OCR a PDF file: extract pages → OCR → return structured results.

    Args:
        pdf_path: Path to PDF file
        engine: 'auto', 'paddle', or 'rapid'
        dpi: Page rendering resolution

    Returns:
        dict of {page_name: {"engine": str, "lines": [{text, score}]}}
    """
    try:
        import fitz  # PyMuPDF
    except ImportError:
        print("PyMuPDF required for PDF support: pip install pymupdf", file=sys.stderr)
        sys.exit(1)

    # Import OCR engines
    sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
    from ocr import ocr_image

    doc = fitz.open(pdf_path)
    results = {}

    with tempfile.TemporaryDirectory(prefix="babata_pdf_") as tmpdir:
        total_pages = len(doc)
        for page_num in range(total_pages):
            page = doc[page_num]
            pix = page.get_pixmap(dpi=dpi)
            img_path = os.path.join(tmpdir, f"page_{page_num+1:04d}.png")
            pix.save(img_path)

            lines, used_engine = ocr_image(img_path, engine=engine)
            results[f"page_{page_num+1}"] = {
                "engine": used_engine,
                "lines": [{"text": t, "score": round(s, 4)} for t, s in lines],
            }
            print(f"  📄 Page {page_num+1}/{total_pages} — {len(lines)} lines ({used_engine})",
                  file=sys.stderr)

    doc.close()
    return results


def main():
    if len(sys.argv) < 2:
        print("Usage: python ocr_pdf.py <document.pdf> [--engine auto|paddle|rapid] [--json]", file=sys.stderr)
        sys.exit(1)

    pdf_path = sys.argv[1]
    engine = "auto"
    output_json = False

    if "--engine" in sys.argv:
        idx = sys.argv.index("--engine")
        if idx + 1 < len(sys.argv):
            engine = sys.argv[idx + 1]
    if "--json" in sys.argv:
        output_json = True

    if not os.path.isfile(pdf_path):
        print(f"Error: file not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    if not pdf_path.lower().endswith('.pdf'):
        print(f"Warning: {pdf_path} doesn't look like a PDF", file=sys.stderr)

    print(f"📖 Processing: {pdf_path}", file=sys.stderr)
    print(f"⚙️  Engine: {engine} | DPI: 300", file=sys.stderr)

    results = ocr_pdf(pdf_path, engine=engine)

    if output_json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for page, data in results.items():
            print(f"\n{'='*60}")
            print(f"  {page} — engine: {data['engine']} | {len(data['lines'])} lines")
            print(f"{'='*60}")
            for item in data['lines']:
                icon = "✅" if item['score'] >= 0.95 else "🟡" if item['score'] >= 0.80 else "⚠️"
                print(f"  {icon} [{item['score']:.2f}] {item['text']}")

    # Summary
    total_lines = sum(len(d["lines"]) for d in results.values() if "lines" in d)
    print(f"\n{'='*60}", file=sys.stderr)
    print(f"✅ Done: {len(results)} pages, {total_lines} text lines", file=sys.stderr)


if __name__ == "__main__":
    main()
