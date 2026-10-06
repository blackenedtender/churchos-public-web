"""Optional PDF export via a locally installed LibreOffice.

Why this exists instead of the browser's Print to PDF (which already works,
zero install, and is what the editor's Print buttons use): this gives a
server-side "download PDF" button that doesn't need a browser tab, useful
for batch-generating files unattended. It is genuinely optional — if
LibreOffice isn't installed, the routes that use this return a clear error
telling the user to use the browser print instead, rather than crashing.

Important: this converts the generated **.docx**, not the HTML letter.
LibreOffice's own HTML import has weak support for the CSS Grid/flexbox the
HTML template uses (the two-column layout would likely collapse), but its
DOCX→PDF conversion is one of the things it's genuinely good at, so
docx_export.py is the real source for this path.
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

# soffice is rarely on PATH by default on macOS or Windows even when
# LibreOffice is installed, so check the common install locations too.
CANDIDATE_PATHS = [
    "soffice",
    "libreoffice",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
]


def find_soffice() -> str | None:
    for candidate in CANDIDATE_PATHS:
        if "/" in candidate or "\\" in candidate:
            if Path(candidate).exists():
                return candidate
        else:
            found = shutil.which(candidate)
            if found:
                return found
    return None


class LibreOfficeNotFound(RuntimeError):
    pass


def docx_bytes_to_pdf_bytes(docx_bytes: bytes, timeout: int = 60) -> bytes:
    soffice = find_soffice()
    if not soffice:
        raise LibreOfficeNotFound(
            "LibreOffice was not found on this machine. Install it free from "
            "https://www.libreoffice.org/download/ (Mac or Windows), or just use "
            "the editor's browser-based Print button instead — no install needed."
        )

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        src = tmp_path / "letter.docx"
        src.write_bytes(docx_bytes)
        result = subprocess.run(
            [soffice, "--headless", "--norestore", "--convert-to", "pdf", "--outdir", str(tmp_path), str(src)],
            capture_output=True, text=True, timeout=timeout,
        )
        out = tmp_path / "letter.pdf"
        if not out.exists():
            raise RuntimeError(
                f"LibreOffice conversion failed (exit {result.returncode}): "
                f"{result.stderr or result.stdout}"
            )
        return out.read_bytes()
