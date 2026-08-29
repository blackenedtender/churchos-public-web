"""ChurchOS document generator — Flask app.

Run: python app.py  (see ../README.md for Mac/Windows setup)

Routes:
  GET  /                          editor UI
  GET  /api/state                 current merge data as JSON
  POST /api/state                 save merge data (church/roster/event/recipients)
  GET  /letters/preview/<i>       recipient i's letter, standalone HTML page
  GET  /letters/print-all         every recipient's letter, one page each
  GET  /letters/docx/<i>          recipient i's letter as a downloadable .docx
  GET  /letters/pdf/<i>           recipient i's letter as PDF, via LibreOffice (needs it installed)
  GET  /envelopes/preview/<i>     recipient i's #10 envelope, standalone HTML page
  GET  /envelopes/print-all       every recipient's envelope, one page each

`?autoprint=1` on any /letters or /envelopes page triggers window.print() on load.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from flask import Flask, Response, abort, jsonify, render_template, request, send_file
import io

from merge.render import build_envelope_context, build_letter_context
from merge.docx_export import letter_docx_bytes
from merge.pdf_export import LibreOfficeNotFound, docx_bytes_to_pdf_bytes

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "state.json"

app = Flask(__name__)


def is_preview_runtime() -> bool:
    """Return whether this request is running on Vercel's ephemeral filesystem."""
    return os.environ.get("VERCEL") == "1"


def load_state() -> dict:
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def save_state(state: dict) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def _recipient(state: dict, index: int) -> dict:
    recipients = state.get("recipients", [])
    if index < 0 or index >= len(recipients):
        abort(404, description="No recipient at that index.")
    return recipients[index]


# --- editor -----------------------------------------------------------

@app.get("/")
def editor():
    return render_template(
        "editor.html", state=load_state(), preview_read_only=is_preview_runtime()
    )


@app.get("/api/state")
def get_state():
    return jsonify(load_state())


@app.post("/api/state")
def post_state():
    if is_preview_runtime():
        return jsonify({
            "ok": False,
            "error": "This Vercel preview uses read-only demo data; changes are not persisted.",
        }), 409
    state = request.get_json(force=True, silent=False)
    if not isinstance(state, dict):
        abort(400, description="Expected a JSON object.")
    save_state(state)
    return jsonify({"ok": True})


# --- letters ------------------------------------------------------------

@app.get("/letters/preview/<int:index>")
def letter_preview(index):
    state = load_state()
    ctx = build_letter_context(state, _recipient(state, index))
    ctx["autoprint"] = request.args.get("autoprint") == "1"
    return render_template("letter.html", **ctx)


@app.get("/letters/print-all")
def letters_print_all():
    state = load_state()
    letters = [build_letter_context(state, r) for r in state.get("recipients", [])]
    return render_template(
        "letters_all.html", letters=letters, autoprint=request.args.get("autoprint") == "1"
    )


@app.get("/letters/docx/<int:index>")
def letter_docx(index):
    state = load_state()
    recipient = _recipient(state, index)
    data = letter_docx_bytes(state, recipient)
    filename = f"invitation-{recipient['name'].replace(' ', '-')}.docx"
    return send_file(
        io.BytesIO(data), as_attachment=True, download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@app.get("/letters/pdf/<int:index>")
def letter_pdf(index):
    state = load_state()
    recipient = _recipient(state, index)
    docx_bytes = letter_docx_bytes(state, recipient)
    try:
        pdf_bytes = docx_bytes_to_pdf_bytes(docx_bytes)
    except LibreOfficeNotFound as e:
        return Response(str(e), status=501, mimetype="text/plain")
    except Exception as e:  # LibreOffice found but the conversion itself failed
        return Response(
            "PDF conversion failed: " + str(e) + "\n\nTry the editor's browser Print button instead — "
            "it doesn't depend on LibreOffice.",
            status=502, mimetype="text/plain",
        )
    filename = f"invitation-{recipient['name'].replace(' ', '-')}.pdf"
    return send_file(io.BytesIO(pdf_bytes), as_attachment=True, download_name=filename, mimetype="application/pdf")


# --- envelopes ------------------------------------------------------------

@app.get("/envelopes/preview/<int:index>")
def envelope_preview(index):
    state = load_state()
    ctx = build_envelope_context(state, _recipient(state, index))
    ctx["autoprint"] = request.args.get("autoprint") == "1"
    return render_template("envelope.html", **ctx)


@app.get("/envelopes/print-all")
def envelopes_print_all():
    state = load_state()
    envelopes = [build_envelope_context(state, r) for r in state.get("recipients", [])]
    return render_template(
        "envelopes_all.html", envelopes=envelopes, autoprint=request.args.get("autoprint") == "1"
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
