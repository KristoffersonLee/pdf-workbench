# Install prompt

## One line

Copy this single line and paste it into your agent:

```text
Install the pdf-workbench skill from https://github.com/KristoffersonLee/pdf-workbench into my agent environment. Detect my runtime and install the skill in the right skills directory, check prerequisites without installing anything, verify with --help, and report the exact commands. Do not install packages or overwrite existing skills without my approval.
```

## Full version

Copy the entire block below if you want the agent to follow explicit steps.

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
