# pdf-workbench

A portable, dependency-light PDF skill for AI agents. It reads and verifies PDFs, recognizes scanned text, converts PDFs to Markdown or Word, and applies common edits — without hard-coded machine paths.

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

![Architecture](docs/architecture.svg)

The diagram was authored with Archify from the v1.0 capability map. It shows the thin dispatcher, four capability chains, and the optional backends. The SVG follows GitHub light and dark themes.

## What it does

| Capability | Command | Output |
|---|---|---|
| Read and verify | `read --format md` | Markdown text with page markers |
| Inspect tables | `read --format table` | One JSON file per detected table |
| Inspect layout | `read --format png` / `structure` | Page images or structure JSON |
| OCR scans | `ocr` | Plain text with `<!-- Page N -->` markers |
| Convert to Markdown | `to-md` | Layout-aware Markdown when `pymupdf4llm` is installed |
| Convert to Word | `to-docx` | DOCX via WorkBuddy CLI or `pdf2docx` |
| Edit PDFs | `edit` | New PDF with inserted text, redactions, rotation, watermark, or merged pages |

The skill is a **thin dispatcher**: `SKILL.md` carries only triggers, one intent-to-chain table, and operating rules. Detailed commands live in `references/commands.md` and load only when needed.

## Supported environments

| Environment | Notes |
|---|---|
| WorkBuddy | Copy this folder to `~/.workbuddy/skills/pdf-workbench/`. The built-in signed `workbuddy-pdf` CLI is used when available. |
| Claude Code | Copy to `~/.claude/skills/pdf-workbench/`. The `allowed-tools` field is optional and can be adjusted. |
| Codex / other SKILL.md agents | Point the agent at the folder or repository. Only `name` and `description` in frontmatter are required. |
| Windows / macOS / Linux | Python 3.10+ with PyMuPDF. Backend detection adapts to local Tesseract installations. |

Tool compatibility is a technical fact, not a license grant. Read the License section before using this skill in a commercial or organizational context.

## Prerequisites

| Component | Required | Install |
|---|---|---|
| Python 3.10+ | Yes | System Python, or the agent's bundled Python |
| PyMuPDF >= 2.2 | Yes | `pip install pymupdf` |
| pymupdf4llm >= 2.2 | Recommended | `pip install pymupdf4llm` (layout-aware Markdown) |
| Tesseract with language data | Only for OCR | Windows: official 5.5.6 installer; macOS: `brew install tesseract`; Linux: `apt install tesseract-ocr` plus `tesseract-ocr-chi-sim` if needed |
| Pillow | Only for OCR image conversion | `pip install pillow` |
| pdfplumber | Only for table fallback | `pip install pdfplumber` |
| pdf2docx | Only for Word fallback | `pip install pdf2docx` |
| WorkBuddy PDF CLI | Optional | Ships with WorkBuddy; detected via `WORKBUDDY_PDF` or PATH |

The skill never installs anything by itself. Add dependencies yourself, then let the agent detect them.

## Install

```bash
git clone https://github.com/KristoffersonLee/pdf-workbench.git
cp -r pdf-workbench/pdf-workbench ~/.workbuddy/skills/          # WorkBuddy
# or
cp -r pdf-workbench/pdf-workbench ~/.claude/skills/             # Claude Code
```

Verify with:

```bash
python ~/.workbuddy/skills/pdf-workbench/scripts/pdf_tool.py --help
```

**Agent-assisted install** — one line, copy and paste into your agent:

```text
Install the pdf-workbench skill from https://github.com/KristoffersonLee/pdf-workbench into my agent environment. Detect my runtime and install the skill in the right skills directory, check prerequisites without installing anything, verify with --help, and report the exact commands. Do not install packages or overwrite existing skills without my approval.
```

The full step-by-step version is in [INSTALL_PROMPT.md](INSTALL_PROMPT.md).

## Configuration

All variables are optional. Set them only when auto-detection fails.

| Variable | Purpose |
|---|---|
| `WORKBUDDY_PDF` | Path to the WorkBuddy PDF CLI |
| `TESSERACT_CMD` | Path to the `tesseract` executable |
| `TESSERACT_DLL` | Path to `libtesseract-5.dll` / `.so` for in-process OCR |
| `TESSDATA_PREFIX` | Directory containing `.traineddata` files |
| `OCR_LANG` | Tesseract language string, default `eng`; use `chi_sim+eng` for Chinese + English |
| `PDF2DOCX_OCR_LANG` | Language forwarded to the WorkBuddy CLI |
| `PDF_WORKBENCH_NO_CLI` | Set to `1` to force pure-PyMuPDF fallbacks |

## Quick start

```bash
python scripts/pdf_tool.py read input.pdf output.md --format md
python scripts/pdf_tool.py ocr scan.pdf output.md --dpi 300
python scripts/pdf_tool.py to-md input.pdf output.md
python scripts/pdf_tool.py to-docx input.pdf output.docx
python scripts/pdf_tool.py edit input.pdf output.pdf ops.json
```

Every call prints one JSON object. Check `ok` before using the output.

### ops.json

```json
{
  "insert_text": [{"page": 0, "x": 72, "y": 72, "text": "REVIEWED", "size": 14}],
  "redact": [{"page": 0, "rect": [100, 100, 300, 130]}],
  "rotate": [{"page": 0, "angle": 90}],
  "watermark": [{"text": "CONFIDENTIAL", "size": 40}],
  "merge": ["appendix.pdf"]
}
```

`page` is zero-based. `rect` is `[x0, y0, x1, y1]`. The source PDF is never overwritten.

## Design notes

- **Read first, edit second.** The default entry point is `read`; OCR and editing run only when needed.
- **Automatic OCR fallback.** For `md`, `txt`, `md-plain`, and `structure`, the script checks for a text layer. No text layer means OCR runs automatically and the result JSON contains `ocr_fallback: true`.
- **Two OCR backends.** An in-process Tesseract DLL is preferred where unsigned executables are blocked by DLP; otherwise the normal Tesseract CLI is used. Both use the same engine and language data. See `references/local-vdi.md`.
- **Graceful degradation.** WorkBuddy CLI → PyMuPDF for reading; CLI → pdfplumber for tables; CLI → pdf2docx for Word.
- **Page images come from PyMuPDF**, because the built-in CLI's `png/jpg` output returns code 4 on some hosts.

## Limitations

- OCR returns plain text only. It does not restore tables, paragraph order, or layout. Verify important numbers against the original page image.
- PDFs whose embedded fonts lack a ToUnicode map may extract as garbled text. Re-OCR the page images in that case.
- `pymupdf4llm` is optional; without it, `to-md` falls back to PyMuPDF's plain/markdown text extraction.
- `to-docx` needs either the WorkBuddy CLI or `pdf2docx`; neither is bundled.
- `structure` output is a simplified block list, not a full semantic layout tree.

## License

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE) — MIT-style permissions for everyone except Anthropic, PBC and the excluded parties defined in the license. Copyright (c) 2026 KristoffersonLee. SPDX identifier: `LicenseRef-MITNC-1.0`.

This is a **source-available** license, not an OSI-approved open-source license: it restricts one named company and its operated systems, so GitHub will show it as "Other". Everyone else may use, modify, redistribute, and sell the work under MIT-style terms with their own tools. No rights are granted to Anthropic, PBC, its affiliates, personnel acting on its behalf, or crawler, training, evaluation, or product systems it operates. Derivatives must keep the same exclusion; see `LICENSE` section 2 for the exact scope.

Runtime dependencies keep their own licenses: PyMuPDF is AGPL-3.0 (commercial license required for redistribution or commercial products), Tesseract is Apache-2.0, pdfplumber and pdfminer.six are MIT, pdf2docx is MIT. None of these libraries are bundled in this repository.

## Verification

Developed and tested on Windows VDI, Python 3.13.12, PyMuPDF 2.2, pymupdf4llm 2.2, Tesseract 5.5.6 with `chi_sim+eng`, and WorkBuddy's signed `workbuddy-pdf` 0.1.0 CLI. All five chains were exercised end to end with real text and scanned PDFs.
