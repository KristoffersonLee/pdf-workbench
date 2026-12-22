---
name: pdf-workbench
description: A portable PDF toolkit for AI agents: read and verify PDFs, extract tables, recognize scanned text, convert to Markdown or Word, and edit PDFs. This skill should be used when the user asks to read or check a PDF, extract table data, OCR a scan, convert a PDF to Markdown or Word, or add watermarks, page numbers, merges, or redactions. Pick one capability chain per task; add no dependencies unless the user agrees; never overwrite the source file.
version: 1.0.0
license: LicenseRef-MITNC-1.0
agent_created: true
allowed-tools: Bash, Read, Write, Glob
---

# PDF workbench

Use only components available in the current environment. Detect them at runtime: PyMuPDF for reading and editing, `pymupdf4llm` for layout-aware Markdown, a Tesseract engine for OCR, and optionally the WorkBuddy PDF CLI for native reading and Word conversion. Do not assume any machine-specific path.

## Pick one chain by intent

| Intent | Chain |
|---|---|
| Read content, check facts, inspect tables | `read --format md`; use `table` for tables and `png` for layout checks |
| Scans or pages without a text layer | `ocr`; `read` falls back to OCR automatically when no text layer is found |
| Deliver Markdown | `to-md`; add `--ocr` for scans |
| Deliver Word | `to-docx` |
| Edit, watermark, page numbers, merge, redact | `edit` with operations supplied as JSON |

Read first, edit second. Every claim must be traceable to the original page. `read` is the default entry point; OCR and editing run only when needed.

## Invocation

```bash
python scripts/pdf_tool.py read input.pdf output.md --format md
python scripts/pdf_tool.py ocr scan.pdf output.md
python scripts/pdf_tool.py to-md input.pdf output.md
python scripts/pdf_tool.py to-docx input.pdf output.docx
python scripts/pdf_tool.py edit input.pdf output.pdf ops.json
```

Full parameters, the `ops.json` schema, environment variables, and platform notes live in `references/commands.md`.

## Operating rules

1. Give each PDF its own output directory; discard failed outputs instead of reusing stale ones.
2. Verify numbers, tables, and formulas against the original page with `read --format png` or `table` before quoting them.
3. OCR returns plain text only: it does not restore tables, paragraph order, or layout. Treat it as an aid, not authority.
4. `edit` writes to a new file and never overwrites the input; check the `ok` field in the JSON result.
5. Do not enable OCR unless requested or required as a fallback; disclose OCR-derived sources in the answer.
