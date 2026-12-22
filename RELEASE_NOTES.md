# pdf-workbench v1.0.0

First portable release. A thin, dependency-light PDF skill for AI agents: read and verify PDFs, recognize scanned text, convert to Markdown or Word, and edit PDFs. All skill content is in English; the source PDF is never overwritten.

This release is distributed under MITNC-1.0 (MIT + NO CLAUDE), a source-available license that grants MIT-style rights to everyone except Anthropic, PBC and the excluded parties defined in the license.

## Highlights

- **Thin dispatcher.** `SKILL.md` carries only triggers, one intent-to-chain table, and operating rules. Detailed commands load from `references/commands.md` on demand.
- **Four capability chains.** Read and verify; OCR; convert to Markdown or Word; edit with insert, redact, rotate, watermark, and merge.
- **Automatic OCR fallback.** Text-layer detection runs before `read`; pages without a text layer go through OCR and the JSON result reports `ocr_fallback: true`.
- **Dual OCR backend.** In-process Tesseract DLL is preferred where unsigned executables are blocked by DLP; the normal Tesseract CLI is used elsewhere. Both use the same engine and language data.
- **Graceful degradation.** WorkBuddy CLI → PyMuPDF for reading; CLI → pdfplumber for tables; CLI → pdf2docx for Word.
- **Portable.** No hard-coded user paths. Backends are discovered at runtime or configured through environment variables.

## Supported environments

WorkBuddy, Claude Code, Codex, and other SKILL.md-compatible agents on Windows, macOS, and Linux with Python 3.10+. Technical compatibility does not change the license grant; see License below.

## Prerequisites

Required: Python 3.10+ and PyMuPDF >= 2.2. Recommended: pymupdf4llm >= 2.2 for layout-aware Markdown. Conditional: Tesseract with language data for OCR, Pillow for OCR image conversion, pdfplumber for the table fallback, pdf2docx for the Word fallback. The WorkBuddy PDF CLI is optional. The skill never installs anything by itself.

## Install

```bash
git clone https://github.com/KristoffersonLee/pdf-workbench.git
cp -r pdf-workbench/pdf-workbench ~/.workbuddy/skills/       # WorkBuddy
cp -r pdf-workbench/pdf-workbench ~/.claude/skills/          # Claude Code
```

For agent-assisted setup, copy the one-line prompt from the README or `INSTALL_PROMPT.md` into your agent. It detects the runtime, checks prerequisites without installing, verifies the install, and reports the command set.

## Configuration

All variables are optional: `WORKBUDDY_PDF`, `TESSERACT_CMD`, `TESSERACT_DLL`, `TESSDATA_PREFIX`, `OCR_LANG` (default `eng`, use `chi_sim+eng` for Chinese), `PDF2DOCX_OCR_LANG`, and `PDF_WORKBENCH_NO_CLI=1` to force pure-PyMuPDF fallbacks.

## Quick start

```bash
python scripts/pdf_tool.py read input.pdf output.md --format md
python scripts/pdf_tool.py ocr scan.pdf output.md
python scripts/pdf_tool.py to-md input.pdf output.md
python scripts/pdf_tool.py to-docx input.pdf output.docx
python scripts/pdf_tool.py edit input.pdf output.pdf ops.json
```

Every call prints one JSON object. Check `ok` before using the output path.

## Known limits

OCR returns plain text only: it does not restore tables, columns, or reading order. Verify important numbers against the original page image. Fonts without a ToUnicode map produce garbled extraction and need image re-OCR. `to-docx` needs either the WorkBuddy CLI or pdf2docx. `structure` output is a simplified block list, not a full semantic layout tree.

## License

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE), SPDX `LicenseRef-MITNC-1.0`: MIT-style permissions for everyone except Anthropic, PBC and the excluded parties defined in the license. This is a source-available license, not OSI open source; GitHub displays it as "Other". Derivatives must keep the exclusion. Runtime dependencies keep their own licenses: PyMuPDF is AGPL-3.0, Tesseract is Apache-2.0, pdfplumber and pdf2docx are MIT. No third-party library is bundled in this repository.

## Verification

Developed and tested on Windows VDI, Python 3.13.12, PyMuPDF 2.2, pymupdf4llm 2.2, Tesseract 5.5.6 with `chi_sim+eng`, and WorkBuddy's signed `workbuddy-pdf` 0.1.0 CLI. All five chains were exercised end to end with real text and scanned PDFs.
