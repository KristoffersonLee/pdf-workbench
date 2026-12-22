#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pdf-workbench unified entry point: read / to-md / to-docx / ocr / edit.

The script degrades gracefully: use the WorkBuddy PDF CLI when present, fall
back to PyMuPDF for reading, and use optional packages for table/Word output.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).parent))
from ocr_engine import has_text_layer, ocr_pdf  # noqa: E402

SCAN_HINTS = ("ocr", "tesseract", "paddleocr", "no text", "scan")


def out(payload):
    print(json.dumps(payload, ensure_ascii=False))


def fail(message):
    out({"ok": False, "error": message})
    sys.exit(1)


def resolve_cli():
    if os.environ.get("PDF_WORKBENCH_NO_CLI") == "1":
        return None
    configured = os.environ.get("WORKBUDDY_PDF")
    if configured and Path(configured).is_file():
        return configured
    return shutil.which("workbuddy-pdf")


def run_cli(args):
    cli = resolve_cli()
    if not cli:
        return None
    env = os.environ.copy()
    tesseract = shutil.which("tesseract") or os.environ.get("TESSERACT_CMD")
    if tesseract:
        env["PDF2DOCX_TESSERACT"] = tesseract
    for key in ("PDF2DOCX_OCR_LANG", "TESSDATA_PREFIX"):
        if os.environ.get(key):
            env[key] = os.environ[key]
    return subprocess.run(
        [cli] + args, capture_output=True, text=True, env=env,
        encoding="utf-8", errors="replace",
    )


def looks_like_scan(proc):
    text = (proc.stderr + " " + proc.stdout).lower()
    return proc.returncode in (4, 5) and any(hint in text for hint in SCAN_HINTS)


def render_pages(src, dst, fmt, dpi):
    folder = Path(dst)
    folder.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(src)
    written = []
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=dpi)
        path = folder / f"page-{i + 1:04d}.{fmt}"
        if fmt == "png":
            pix.save(str(path))
        else:
            try:
                pix.save(str(path), jpg_quality=90)
            except TypeError:
                from PIL import Image
                Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(
                    str(path), quality=90,
                )
        written.append(str(path))
    doc.close()
    return {"output": str(folder), "pages": len(written), "engine": "pymupdf"}


def extract_text(src, markdown=False):
    doc = pymupdf.open(src)
    chunks = []
    for i, page in enumerate(doc):
        try:
            text = page.get_text("markdown" if markdown else "text")
        except Exception:
            text = page.get_text()
        chunks.append(f"<!-- Page {i + 1} -->\n\n{text.strip()}")
    doc.close()
    return "\n\n".join(chunks) + "\n"


def extract_structure(src, dst):
    doc = pymupdf.open(src)
    pages = []
    for i, page in enumerate(doc):
        data = page.get_text("dict")
        blocks = [
            {"type": b.get("type"), "bbox": b.get("bbox"),
             "lines": ["".join(s.get("text", "") for s in l.get("spans", []))
                       for l in b.get("lines", [])]}
            for b in data.get("blocks", []) if b.get("type") == 0
        ]
        pages.append({"page": i + 1, "blocks": blocks})
    doc.close()
    Path(dst).write_text(json.dumps({"pages": pages}, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"output": str(dst), "pages": len(pages), "engine": "pymupdf"}


def extract_tables(src, dst):
    try:
        import pdfplumber
    except ImportError:
        fail("Table extraction needs the WorkBuddy CLI or `pip install pdfplumber`")
        return
    folder = Path(dst)
    folder.mkdir(parents=True, exist_ok=True)
    count = 0
    with pdfplumber.open(src) as pdf:
        for i, page in enumerate(pdf.pages):
            for j, table in enumerate(page.extract_tables()):
                path = folder / f"page-{i + 1:04d}-table-{j + 1}.json"
                path.write_text(json.dumps(table, ensure_ascii=False, indent=2), encoding="utf-8")
                count += 1
    out({"ok": True, "action": "read", "format": "table",
         "output": str(folder), "tables": count, "engine": "pdfplumber"})


def cmd_read(args):
    fmt = args.format
    if fmt in ("png", "jpg"):
        out({"ok": True, "action": "read", "format": fmt,
             **render_pages(args.input, args.output, fmt, args.dpi)})
        return
    if fmt == "table":
        proc = run_cli([args.input, args.output, "-f", fmt, "--json",
                        "--table-format", "json"])
        if proc and proc.returncode == 0:
            out({"ok": True, "action": "read", "format": fmt,
                 "output": str(args.output), "engine": "workbuddy-pdf"})
            return
        return extract_tables(args.input, args.output)

    if fmt in ("md", "txt", "md-plain", "structure") and not has_text_layer(args.input):
        out({"ok": True, "action": "read", "format": fmt, "ocr_fallback": True,
             **ocr_pdf(args.input, args.output)})
        return
    proc = run_cli([args.input, args.output, "-f", fmt, "--json"])
    if proc and proc.returncode == 0:
        out({"ok": True, "action": "read", "format": fmt, "output": str(args.output),
             "ocr_fallback": False, "engine": "workbuddy-pdf"})
        return
    if proc and looks_like_scan(proc):
        out({"ok": True, "action": "read", "format": fmt, "ocr_fallback": True,
             **ocr_pdf(args.input, args.output)})
        return
    if fmt == "structure":
        out({"ok": True, "action": "read", "format": fmt, "ocr_fallback": False,
             **extract_structure(args.input, args.output)})
        return
    text = extract_text(args.input, markdown=fmt in ("md", "md-plain"))
    Path(args.output).write_text(text, encoding="utf-8")
    out({"ok": True, "action": "read", "format": fmt, "output": str(args.output),
         "ocr_fallback": False, "engine": "pymupdf"})


def cmd_to_md(args):
    if args.ocr:
        out({"ok": True, "action": "to-md", **ocr_pdf(args.input, args.output)})
        return
    try:
        import pymupdf4llm
        text = pymupdf4llm.to_markdown(str(args.input))
        engine = "pymupdf4llm"
    except ImportError:
        text = extract_text(args.input, markdown=True)
        engine = "pymupdf"
    if len(text.strip()) == 0 and not has_text_layer(args.input):
        out({"ok": True, "action": "to-md", "ocr_fallback": True,
             **ocr_pdf(args.input, args.output)})
        return
    Path(args.output).write_text(text, encoding="utf-8")
    out({"ok": True, "action": "to-md", "output": str(args.output),
         "chars": len(text), "engine": engine, "ocr_fallback": False})


def cmd_to_docx(args):
    extra = ["--ocr"] if args.ocr else []
    proc = run_cli([args.input, args.output, "-f", "docx"] + extra)
    if proc and proc.returncode == 0:
        out({"ok": True, "action": "to-docx", "output": str(args.output),
             "engine": "workbuddy-pdf"})
        return
    try:
        from pdf2docx import Converter
    except ImportError:
        fail("Word conversion needs the WorkBuddy CLI or `pip install pdf2docx`")
        return
    converter = Converter(args.input)
    converter.convert(args.output)
    converter.close()
    out({"ok": True, "action": "to-docx", "output": str(args.output),
         "engine": "pdf2docx"})


def cmd_ocr(args):
    out({"ok": True, "action": "ocr", **ocr_pdf(args.input, args.output, args.dpi)})


def cmd_edit(args):
    ops = json.loads(Path(args.ops).read_text(encoding="utf-8"))
    doc = pymupdf.open(args.input)
    for item in ops.get("insert_text", []):
        doc[item["page"]].insert_text(
            (item["x"], item["y"]), item["text"],
            fontsize=item.get("size", 12), color=(1, 0, 0),
        )
    for item in ops.get("redact", []):
        doc[item["page"]].add_redact_annot(pymupdf.Rect(item["rect"]), fill=(1, 1, 1))
    for item in ops.get("rotate", []):
        doc[item["page"]].set_rotation(item["angle"])
    for item in ops.get("watermark", []):
        for page in doc:
            page.insert_text(
                (72, page.rect.height - 72), item["text"],
                fontsize=item.get("size", 40), color=(0.8, 0.8, 0.8),
            )
    for extra in ops.get("merge", []):
        doc.insert_pdf(pymupdf.open(extra))
    doc.save(args.output)
    doc.close()
    pages = pymupdf.open(args.output).page_count
    out({"ok": True, "action": "edit", "output": str(args.output), "pages": pages,
         "engine": "pymupdf"})


def main():
    p = argparse.ArgumentParser(description="Portable PDF toolkit for agents")
    sub = p.add_subparsers(dest="action", required=True)
    q = sub.add_parser("read")
    q.add_argument("input")
    q.add_argument("output")
    q.add_argument("--format", default="md")
    q.add_argument("--dpi", type=int, default=150)
    q.set_defaults(func=cmd_read)
    q = sub.add_parser("to-md")
    q.add_argument("input")
    q.add_argument("output")
    q.add_argument("--ocr", action="store_true")
    q.set_defaults(func=cmd_to_md)
    q = sub.add_parser("to-docx")
    q.add_argument("input")
    q.add_argument("output")
    q.add_argument("--ocr", action="store_true")
    q.set_defaults(func=cmd_to_docx)
    q = sub.add_parser("ocr")
    q.add_argument("input")
    q.add_argument("output")
    q.add_argument("--dpi", type=int, default=300)
    q.set_defaults(func=cmd_ocr)
    q = sub.add_parser("edit")
    q.add_argument("input")
    q.add_argument("output")
    q.add_argument("ops")
    q.set_defaults(func=cmd_edit)
    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
