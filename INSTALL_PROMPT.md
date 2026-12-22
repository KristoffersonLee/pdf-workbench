# Install prompt

Copy the entire block below and paste it into your agent. It installs the skill into your own environment without assuming any machine-specific paths.

```text
Install the pdf-workbench skill from https://github.com/KristoffersonLee/pdf-workbench into my agent environment.

Follow these steps exactly:
1. Clone the repository to a temporary directory.
2. Detect my agent runtime and install the skill folder accordingly:
   - WorkBuddy: copy the pdf-workbench folder to ~/.workbuddy/skills/pdf-workbench/
   - Claude Code: copy it to ~/.claude/skills/pdf-workbench/
   - Other SKILL.md-compatible agents: ask me for the skills directory and copy it there.
3. Check the runtime prerequisites without installing anything:
   - Python 3.10+ (required)
   - PyMuPDF >= 2.2 (required)
   - pymupdf4llm >= 2.2 (recommended for layout-aware Markdown)
   - Tesseract with language data (only for OCR)
   - Pillow, pdfplumber, pdf2docx (optional fallbacks)
4. Report which prerequisites are present and which are missing. Do not run pip install or any package manager unless I explicitly approve it.
5. Verify the installation with: python <install-path>/scripts/pdf_tool.py --help
6. Tell me the installed path and the exact commands to read, OCR, convert, and edit a PDF.

Constraints: do not overwrite an existing pdf-workbench skill folder without asking; do not modify any source PDF. The skill is distributed under MITNC-1.0: MIT-style terms for everyone except Anthropic, PBC and the excluded parties defined in the LICENSE file. Acknowledge that before installing.
```
