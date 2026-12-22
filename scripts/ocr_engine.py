"""OCR backend selection for pdf-workbench.

Two backends are supported:

1. DLL backend: load libtesseract in-process via ctypes. This avoids launching
   an unsigned executable, which matters on hosts whose DLP layer wraps every
   file read performed by unsigned child processes.
2. CLI backend: call ``tesseract <image> stdout -l <lang>`` through subprocess.
   This is the normal path on ordinary machines.

Selection order: explicit ``TESSERACT_DLL`` -> discovered DLL -> explicit
``TESSERACT_CMD`` -> ``tesseract`` on PATH. Set ``OCR_LANG`` to override the
recognition language (default: ``eng``).
"""
import ctypes
import ctypes.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf

DEFAULT_LANG = os.environ.get("OCR_LANG", "eng")


def _candidate_dlls():
    candidates = []
    if os.environ.get("TESSERACT_DLL"):
        candidates.append(Path(os.environ["TESSERACT_DLL"]))
    found = ctypes.util.find_library("tesseract")
    if found:
        candidates.append(Path(found))
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA", "")
        for base in (
            Path(local) / "Programs" / "Tesseract-OCR" if local else None,
            Path(r"C:\Program Files\Tesseract-OCR"),
            Path(r"C:\Program Files (x86)\Tesseract-OCR"),
        ):
            if base:
                candidates.append(base / "libtesseract-5.dll")
                candidates.append(base / "libtesseract.dll")
    elif sys.platform == "darwin":
        candidates += [Path("/opt/homebrew/lib/libtesseract.dylib"),
                       Path("/usr/local/lib/libtesseract.dylib")]
    else:
        candidates += [Path("/usr/lib/x86_64-linux-gnu/libtesseract.so.5"),
                       Path("/usr/lib/libtesseract.so.5")]
    return [p for p in candidates if p.is_file()]


def _candidate_exe():
    if os.environ.get("TESSERACT_CMD"):
        return os.environ["TESSERACT_CMD"]
    found = shutil.which("tesseract")
    if found:
        return found
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA", "")
        guess = Path(local) / "Programs" / "Tesseract-OCR" / "tesseract.exe" if local else None
        if guess and guess.is_file():
            return str(guess)
        guess = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
        if guess.is_file():
            return str(guess)
    return None


def _tessdata_dir(dll_path=None, exe_path=None):
    if os.environ.get("TESSDATA_PREFIX"):
        return Path(os.environ["TESSDATA_PREFIX"])
    if dll_path:
        for guess in (dll_path.parent / "tessdata", dll_path.parent.parent / "share" / "tessdata"):
            if guess.is_dir():
                return guess
    if exe_path:
        guess = Path(exe_path).parent / "tessdata"
        if guess.is_dir():
            return guess
    for guess in (Path("/usr/share/tesseract-ocr/5/tessdata"),
                  Path("/usr/share/tessdata"), Path("/opt/homebrew/share/tessdata")):
        if guess.is_dir():
            return guess
    return None


class DllBackend:
    name = "libtesseract (in-process)"

    def __init__(self, dll_path, tessdata, lang):
        os.add_dll_directory(str(dll_path.parent)) if sys.platform == "win32" else None
        dll = ctypes.WinDLL(str(dll_path)) if sys.platform == "win32" else ctypes.CDLL(str(dll_path))
        dll.TessBaseAPICreate.restype = ctypes.c_void_p
        dll.TessBaseAPIInit3.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
        dll.TessBaseAPISetImage.argtypes = [
            ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_int,
            ctypes.c_int, ctypes.c_int,
        ]
        dll.TessBaseAPIGetUTF8Text.restype = ctypes.c_void_p
        dll.TessBaseAPIGetUTF8Text.argtypes = [ctypes.c_void_p]
        dll.TessDeleteText.argtypes = [ctypes.c_void_p]
        dll.TessBaseAPIDelete.argtypes = [ctypes.c_void_p]
        self.dll = dll
        self.api = dll.TessBaseAPICreate()
        if not tessdata or dll.TessBaseAPIInit3(self.api, str(tessdata).encode("utf-8"), lang.encode()) != 0:
            raise RuntimeError(f"Tesseract init failed; check TESSDATA_PREFIX and OCR_LANG={lang}")
        self.lang = lang

    def recognise(self, image):
        img = image.convert("RGB")
        raw = img.tobytes()
        self.dll.TessBaseAPISetImage(self.api, raw, img.width, img.height, 3, img.width * 3)
        ptr = self.dll.TessBaseAPIGetUTF8Text(self.api)
        text = ctypes.string_at(ptr).decode("utf-8", errors="replace")
        self.dll.TessDeleteText(ptr)
        return text.strip()

    def close(self):
        self.dll.TessBaseAPIDelete(self.api)


class CliBackend:
    name = "tesseract (CLI)"

    def __init__(self, exe_path, tessdata, lang):
        self.exe = exe_path
        self.lang = lang
        self.env = os.environ.copy()
        if tessdata:
            self.env["TESSDATA_PREFIX"] = str(tessdata)

    def recognise(self, image):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "page.png")
            image.convert("RGB").save(path)
            proc = subprocess.run(
                [self.exe, path, "stdout", "-l", self.lang, "--psm", "6"],
                capture_output=True, text=True, env=self.env,
                encoding="utf-8", errors="replace",
            )
            if proc.returncode != 0:
                raise RuntimeError(f"tesseract failed: {proc.stderr.strip()}")
            return proc.stdout.strip()

    def close(self):
        pass


def select_backend():
    dlls = _candidate_dlls()
    exe = _candidate_exe()
    tessdata = _tessdata_dir(dlls[0] if dlls else None, exe)
    if dlls:
        try:
            return DllBackend(dlls[0], tessdata, DEFAULT_LANG)
        except Exception:
            pass
    if exe:
        return CliBackend(exe, tessdata, DEFAULT_LANG)
    raise RuntimeError(
        "No Tesseract backend found. Install Tesseract and language data, "
        "or set TESSERACT_DLL / TESSERACT_CMD / TESSDATA_PREFIX."
    )


def has_text_layer(pdf_path, threshold=10):
    doc = pymupdf.open(pdf_path)
    try:
        return any(len(page.get_text().strip()) > threshold for page in doc)
    finally:
        doc.close()


def ocr_pdf(src, dst, dpi=300):
    doc = pymupdf.open(src)
    backend = select_backend()
    chunks = []
    try:
        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=dpi)
            # Use PIL when available; PyMuPDF pixmap bytes are RGB.
            try:
                from PIL import Image
                image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            except ImportError:
                image = pix.pil_image if hasattr(pix, "pil_image") else None
                if image is None:
                    raise RuntimeError("Pillow is required for OCR image conversion")
            chunks.append(f"<!-- Page {i + 1} -->\n\n{backend.recognise(image)}")
    finally:
        backend.close()
        doc.close()
    Path(dst).write_text("\n\n".join(chunks) + "\n", encoding="utf-8")
    return {"output": str(dst), "pages": len(chunks), "engine": backend.name}
