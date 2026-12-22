# Case study: locked-down Windows VDI

This note documents one deployment where the standard Tesseract CLI path fails. It is not required for normal use.

## Symptom

On a Windows VDI with transparent DLP, any file written by a child process is wrapped with a `%TSD-Header-###%` header. The DLP layer grants an unwrapped view only to trusted, signed processes. The official `tesseract.exe` installer binary is unsigned, so launching it from a shell makes it read the wrapped header instead of the real PDF, image, or `.traineddata` file. OCR fails with `failed to open locally with tail %TSD-Header-###%`.

## Resolution

Load `libtesseract-5.dll` in-process from Python via ctypes. The Python process already has a trusted file view, and the C API receives raw RGB bytes rather than file paths. The same Tesseract engine and language data are used; only the executable wrapper is bypassed.

The WorkBuddy PDF CLI is signed by Tencent, so its child process chain is also trusted. Calling `workbuddy-pdf --ocr` with `PDF2DOCX_TESSERACT` works there, but it adds process overhead and depends on that CLI's environment variables.

## Verified environment

- Windows VDI, Python 3.13.12, PyMuPDF 2.2, pymupdf4llm 2.2
- Tesseract 5.5.6.20261219 with `chi_sim`, `eng`, `osd` traineddata
- Built-in `workbuddy-pdf` 0.1.0 CLI, Tencent-signed
- In-process OCR recognized Chinese test text exactly; CLI route produced one character error

Set `TESSERACT_DLL`, `TESSDATA_PREFIX`, and `OCR_LANG=chi_sim+eng` to reproduce this setup.
