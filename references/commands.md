# Command reference

## Entry point

Run the script with the Python interpreter that has PyMuPDF installed:

```bash
python scripts/pdf_tool.py <action> [arguments]
```

The script prints one JSON object per invocation. Always check `ok` before using the output path.

## Actions

| Action | Arguments | Result |
|---|---|---|
| `read` | `input output --format {md,txt,md-plain,structure,table,png,jpg} [--dpi N]` | Text, structure JSON, table JSON files, or page images |
| `to-md` | `input output [--ocr]` | Markdown file; layout-aware when `pymupdf4llm` is installed |
| `to-docx` | `input output [--ocr]` | Word file via WorkBuddy CLI or `pdf2docx` |
| `ocr` | `input output [--dpi N]` | Markdown with `<!-- Page N -->` headings |
| `edit` | `input output ops.json` | New PDF with requested changes |

`read` automatically falls back to OCR for `md`, `txt`, `md-plain`, and `structure` when the document has no text layer. `to-md` falls back when extraction returns zero characters. `png` and `jpg` are rendered by PyMuPDF, not by the CLI.

## ops.json

```json
{
  "insert_text": [{"page": 0, "x": 72, "y": 72, "text": "REVIEWED", "size": 14}],
  "redact": [{"page": 0, "rect": [100, 100, 300, 130]}],
  "rotate": [{"page": 0, "angle": 90}],
  "watermark": [{"text": "CONFIDENTIAL", "size": 40}],
  "merge": ["appendix.pdf"]
}
```

`page` is zero-based. `rect` is `[x0, y0, x1, y1]` in PDF points. `merge` appends whole PDFs in the listed order.

## Environment variables

| Variable | Purpose |
|---|---|
| `WORKBUDDY_PDF` | Absolute path to the WorkBuddy PDF CLI; otherwise the CLI is found on PATH |
| `TESSERACT_CMD` | Absolute path to `tesseract.exe` / `tesseract` |
| `TESSERACT_DLL` | Absolute path to `libtesseract-5.dll` / `libtesseract.so` for in-process OCR |
| `TESSDATA_PREFIX` | Directory containing `.traineddata` files |
| `OCR_LANG` | Tesseract language string; default `eng`; use `chi_sim+eng` for Chinese + English |
| `PDF2DOCX_OCR_LANG` | Language passed to the WorkBuddy CLI when `--ocr` is used |
| `PDF_WORKBENCH_NO_CLI` | Set to `1` to ignore the WorkBuddy CLI and force pure-PyMuPDF fallbacks |

## Backend selection

- Reading: WorkBuddy CLI when available, otherwise PyMuPDF text extraction.
- Tables: WorkBuddy CLI when available, otherwise `pdfplumber`.
- Word: WorkBuddy CLI when available, otherwise `pdf2docx`.
- OCR: in-process Tesseract DLL first, then the Tesseract CLI. The DLL path matters on hosts where unsigned executables are blocked by a DLP layer; see `references/local-vdi.md`.

## Limits

- OCR yields plain text only. It does not reconstruct tables, columns, or reading order.
- PDFs with custom fonts lacking a ToUnicode map may extract as garbled text. Re-OCR the page images instead.
- Very large PDFs should be processed page by page; the script writes one output directory per document.
