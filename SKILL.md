---
name: babata-superocr
version: 2.0.0
description: |
  Babata SuperOCR v2.0.0 — Dual-engine OCR (PaddleOCR + RapidOCR) with auto-routing, PDF support, Windows clipboard capture, batch processing, and optional IMA knowledge base upload.
  Use when: OCR, image text extraction, PDF to text, handwriting recognition, scanned documents, screenshot text extraction.
  NOT for: video, audio, real-time camera feed.
metadata:
  openclaw:
    emoji: 📝
    requires:
      bins: [python]
      pip:
        - rapidocr-onnxruntime>=1.4.0
        - pillow>=10.0.0
      optional_pip:
        - paddlepaddle paddleocr    # high accuracy for printed docs
        - pymupdf                    # PDF support
      env:
        - PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python  # fix paddlepaddle + protobuf >=4.x compat
---

# Babata SuperOCR 📝 v2.0

> Dual-engine local OCR. PaddleOCR (99% accuracy) + RapidOCR (fast/handwriting). Auto-routing. No API. No quota.

## Architecture

```
Input: Image / Screenshot / PDF / Folder
         │
    ┌────┴────┐
    │  ocr.py  │ ← Unified CLI (auto-routes engines)
    └────┬────┘
         │
    ┌────┴────┐
    ↓         ↓
┌────────┐ ┌────────┐
│Paddle  │ │ Rapid  │
│OCR     │ │ OCR    │
│(printed)│ │(handwrite)│
└───┬────┘ └───┬────┘
    │         │
    └────┬────┘
         ↓
    text output / JSON / Markdown
```

## Engine Selection

| Scenario | Engine | Why |
|:---------|:------:|:-----|
| 印刷文档/合同/报告 | PaddleOCR PP-OCRv4 | 99% accuracy on Chinese |
| 手写体/签名/便签 | RapidOCR | 60-85% handwriting |
| 截图表单/UI文字 | RapidOCR (fast) | <1s per image |
| PDF扫描件 | auto → RapidOCR | auto per-page |
| 混合文档 | auto (paddle→rapid fallback) | dual pass |

## Installation

```bash
# Core (required)
pip install rapidocr-onnxruntime pillow

# For high accuracy on printed docs (optional)
pip install paddlepaddle paddleocr

# For PDF support (optional)
pip install pymupdf

# For clipboard screenshot (included with pillow)
```

## CLI Usage

```bash
# Single image — auto engine routing
python scripts/ocr.py screenshot.png

# Single image — specific engine
python scripts/ocr.py document.jpg --engine paddle

# Clipboard screenshot (Windows)
python scripts/ocr.py --clipboard

# PDF — extract pages as images, OCR each page
python scripts/ocr.py report.pdf --engine rapid

# Batch directory
python scripts/ocr.py scans/ --recursive

# JSON output
python scripts/ocr.py image.png --json

# Markdown output
python scripts/ocr.py image.png --markdown
```

### Per-Engine Scripts

```bash
# PaddleOCR (printed docs)
python scripts/ocr_paddle.py image.jpg [--json]

# RapidOCR (handwriting/quick)
python scripts/ocr_rapid.py image.jpg [--json]

# PDF dedicated
python scripts/ocr_pdf.py document.pdf [--engine auto|paddle|rapid] [--json]
```

## Batch Processing

```bash
# All images in folder
python scripts/ocr_batch.py /path/to/images/ [--json] [--recursive]

# Benchmark: compare engine speed & accuracy
python scripts/ocr_benchmark.py /path/to/images/
```

## Output Formats

### Terminal (default)
```
📄 screenshot.png — engine: rapid | 11 lines
--------------------------------------------------
  ✅ [0.93] Tokens95,328,453
  ✅ [1.00] 2026-06-02
  🟡 [0.88] 56,532,255tokens
  ✅ [1.00] 输入 (命中缓存)
  🟡 [0.86] 27,392,640tokens
```

### JSON (`--json`)
```json
{
  "lines": [
    {"text": "Tokens95,328,453", "score": 0.9267},
    {"text": "2026-06-02", "score": 0.9997}
  ],
  "engine": "rapid"
}
```

## Protobuf Compatibility

PaddlePaddle 2.6.x is incompatible with protobuf >=4.x. The `ocr_paddle.py` and `ocr.py` scripts
set `PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python` at startup to work around this.

If you encounter protobuf errors, set this env var manually:
```bash
# PowerShell
$env:PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION = "python"
python scripts/ocr_paddle.py image.jpg
```

## Changelog

### v2.0.0 (2026-06-02)
- Unified `ocr.py` CLI with argparse
- Auto-routing: PaddleOCR → RapidOCR fallback
- PDF support via PyMuPDF (300dpi page extraction)
- Windows clipboard screenshot (`--clipboard`)
- Markdown output (`--markdown`)
- JSON output (`--json`)
- Optional IMA knowledge base upload (`--ima --kb-id`)
- `requirements.txt` with optional dependency docs
- `ocr_pdf.py` — dedicated PDF OCR script
- `.gitignore` for distribution

### v1.0.0 (alpha)
- Separate PaddleOCR and RapidOCR scripts
- Basic batch and benchmark tools
- Local-only, no API dependencies

## Scripts Index

| Script | Version | Purpose |
|:-------|:-------:|:--------|
| `scripts/ocr.py` | v2.0 | **Unified CLI** — auto-routing, PDF, clipboard, batch |
| `scripts/ocr_paddle.py` | v2.0 | PaddleOCR engine (printed docs) |
| `scripts/ocr_rapid.py` | v2.0 | RapidOCR engine (handwriting/quick) |
| `scripts/ocr_pdf.py` | v2.0 | PDF OCR pipeline |
| `scripts/ocr_batch.py` | v1.0 | Batch processing with auto-routing |
| `scripts/ocr_benchmark.py` | v1.0 | Engine speed & accuracy benchmarking |

## Repository

Source: [github.com/meta-evo-creator/babata-superocr](https://github.com/meta-evo-creator/babata-superocr)

## LEARNED PATTERNS

### Dual-engine local-first
No API. No network. No quota. PaddleOCR for docs, RapidOCR for handwriting. Simple, reliable, always available.

### Protobuf workaround required on Windows
PaddlePaddle 2.6.x + protobuf >=4.x = crash on import.
Two known fixes:
1. `PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python` (env var, baked into scripts)
2. `pip install protobuf==3.20.3` (downgrade)

### PDF is just image + OCR
No separate PDF OCR engine needed. Extract pages as 300dpi images → OCR each → combine. Works for any language.
