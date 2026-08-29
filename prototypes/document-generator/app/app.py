"""ChurchOS document generator — Flask app.

Run: python app.py  (see ../README.md for Mac/Windows setup)

Every route below except /login requires a signed-in FSBFMC staff account
(see models.py, auth is Flask-Login + a hand-seeded users table — run
scripts/seed_admin.py to create the first one). Documents (church + roster
+ event + recipients) are stored in the database, not on disk — see
"Persistence" in README.md for what that needs to actually be durable on
Vercel.

Routes:
  GET/POST /login                 sign in
  POST     /logout                sign out
  GET      /                          editor UI for the active draft
  GET      /documents                 list saved drafts (JSON)
  POST     /documents/new             create a new blank draft
  GET      /api/state                 active draft's merge data as JSON
  POST     /api/state                 save merge data (church/roster/event/recipients)
  GET  /letters/preview/<i>       recipient i's letter, standalone HTML page
  GET  /letters/print-all         every recipient's letter, one page each
  GET  /letters/docx/<i>          recipient i's letter as a downloadable .docx
  GET  /letters/pdf/<i>           recipient i's letter as PDF, via LibreOffice (needs it installed)
  GET  /envelopes/preview/<i>     recipient i's #10 envelope, standalone HTML page
  GET  /envelopes/print-all       every recipient's envelope, one page each

`?autoprint=1` on any /letters or /envelopes page triggers window.print() on load.
"""
from __future__ import annotations

import copy
import io
import json
import os
import secrets
from pathlib import Path

from flask import Flask, Response, abort, jsonify, redirect, render_template, request, send_file, url_for
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash

from models import Document, User, db
from merge.render import OCCASIONS, build_envelope_context, build_letter_context
from merge.docx_export import letter_docx_bytes
from merge.pdf_export import LibreOfficeNotFound, docx_bytes_to_pdf_bytes

BASE_DIR = Path(__file__).resolve().parent
SEED_TEMPLATE_FILE = BASE_DIR / "data" / "state.json"

app = Flask(__name__)


def is_vercel() -> bool:
    return os.environ.get("VERCEL") == "1"


# --- database + session config ------------------------------------------
# On Vercel there is no durable local disk, so a Postgres URL (set once the
# `neon` storage integration is installed — see README.md "Persistence")
# is required for drafts to survive between requests. Without one, this
# falls back to a SQLite file so the app still runs and is honest about it
# (see db_is_durable(), surfaced in the editor UI) rather than pretending.
_db_url = (
    os.environ.get("DATABASE_URL")
    or os.environ.get("POSTGRES_URL")
    or os.environ.get("POSTGRES_PRISMA_URL")
)
if _db_url:
    if _db_url.startswith("postgres://"):
        _db_url = _db_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif _db_url.startswith("postgresql://") and "+psycopg" not in _db_url:
        _db_url = _db_url.replace("postgresql://", "postgresql+psycopg://", 1)
else:
    _sqlite_path = Path("/tmp/local.db") if is_vercel() else (BASE_DIR / "data" / "local.db")
    _db_url = f"sqlite:///{_sqlite_path}"

app.config["SQLALCHEMY_DATABASE_URI"] = _db_url
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}


def db_is_durable() -> bool:
    """False when we're on the SQLite fallback — data can vanish on the next cold start."""
    return not app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite:")


# SECRET_KEY signs session cookies. On Vercel this MUST be a real, fixed env
# var — a per-process random key would silently log everyone out every time
# a new function instance spins up. We still set something so the app runs
# rather than crashing, but session_key_is_configured() drives a visible
# warning instead of pretending it's fine.
_secret = os.environ.get("SECRET_KEY")
app.config["SECRET_KEY"] = _secret or secrets.token_hex(32)


def session_key_is_configured() -> bool:
    return bool(_secret)


db.init_app(app)
with app.app_context():
    db.create_all()

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def load_seed_template() -> dict:
    with open(SEED_TEMPLATE_FILE, encoding="utf-8") as f:
        return json.load(f)


def _get_or_create_default_document() -> Document:
    doc = Document.query.order_by(Document.updated_at.desc()).first()
    if doc is None:
        doc = Document(kind="invitation", name="FSBFMC Invitation", data=load_seed_template())
        db.session.add(doc)
        db.session.commit()
    return doc


def _active_document(doc_id: int | None = None) -> Document:
    """The draft the editor/preview/export routes should act on right now.

    A `?doc=<id>` query param on the editor page switches it (and is
    remembered in the session for the preview/export routes, which don't
    carry the query param themselves).
    """
    from flask import session

    if doc_id:
        doc = db.session.get(Document, doc_id)
        if doc is not None:
            session["active_doc_id"] = doc.id
            return doc
    sid = session.get("active_doc_id")
    if sid:
        doc = db.session.get(Document, sid)
        if doc is not None:
            return doc
    doc = _get_or_create_default_document()
    session["active_doc_id"] = doc.id
    return doc


def _recipient(state: dict, index: int) -> dict:
    recipients = state.get("recipients", [])
    if index < 0 or index >= len(recipients):
        abort(404, description="No recipient at that index.")
    return recipients[index]


# --- auth -----------------------------------------------------------------

@app.get("/login")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("editor"))
    return render_template("login.html", error=None)


@app.post("/login")
def login_post():
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    user = User.query.filter_by(email=email).first()
    if user is None or not check_password_hash(user.password_hash, password):
        return render_template("login.html", error="Incorrect email or password."), 401
    login_user(user)
    return redirect(url_for("editor"))


@app.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


# --- editor -----------------------------------------------------------

@app.get("/")
@login_required
def editor():
    doc = _active_document(request.args.get("doc", type=int))
    documents = Document.query.order_by(Document.updated_at.desc()).all()
    return render_template(
        "editor.html",
        state=doc.data,
        document=doc,
        documents=documents,
        occasions=OCCASIONS,
        db_is_durable=db_is_durable(),
        session_key_is_configured=session_key_is_configured(),
    )


@app.get("/documents")
@login_required
def list_documents():
    docs = Document.query.order_by(Document.updated_at.desc()).all()
    return jsonify([
        {"id": d.id, "name": d.name, "kind": d.kind, "updated_at": d.updated_at.isoformat()}
        for d in docs
    ])


@app.post("/documents/new")
@login_required
def new_document():
    body = request.get_json(silent=True) or {}
    name = (body.get("name") or "").strip() or "Untitled draft"
    doc = Document(kind="invitation", name=name, data=copy.deepcopy(load_seed_template()))
    db.session.add(doc)
    db.session.commit()
    from flask import session
    session["active_doc_id"] = doc.id
    return jsonify({"ok": True, "id": doc.id})


@app.get("/api/state")
@login_required
def get_state():
    return jsonify(_active_document().data)


@app.post("/api/state")
@login_required
def post_state():
    state = request.get_json(force=True, silent=False)
    if not isinstance(state, dict):
        abort(400, description="Expected a JSON object.")
    doc = _active_document()
    doc.data = state
    doc.updated_by_id = current_user.id
    db.session.commit()
    return jsonify({"ok": True, "durable": db_is_durable()})


# --- letters ------------------------------------------------------------

@app.get("/letters/preview/<int:index>")
@login_required
def letter_preview(index):
    state = _active_document().data
    ctx = build_letter_context(state, _recipient(state, index))
    ctx["autoprint"] = request.args.get("autoprint") == "1"
    return render_template("letter.html", **ctx)


@app.get("/letters/print-all")
@login_required
def letters_print_all():
    state = _active_document().data
    letters = [build_letter_context(state, r) for r in state.get("recipients", [])]
    return render_template(
        "letters_all.html", letters=letters, autoprint=request.args.get("autoprint") == "1"
    )


@app.get("/letters/docx/<int:index>")
@login_required
def letter_docx(index):
    state = _active_document().data
    recipient = _recipient(state, index)
    data = letter_docx_bytes(state, recipient)
    filename = f"invitation-{(recipient['name'] or 'recipient').replace(' ', '-')}.docx"
    return send_file(
        io.BytesIO(data), as_attachment=True, download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@app.get("/letters/pdf/<int:index>")
@login_required
def letter_pdf(index):
    state = _active_document().data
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
    filename = f"invitation-{(recipient['name'] or 'recipient').replace(' ', '-')}.pdf"
    return send_file(io.BytesIO(pdf_bytes), as_attachment=True, download_name=filename, mimetype="application/pdf")


# --- envelopes ------------------------------------------------------------

@app.get("/envelopes/preview/<int:index>")
@login_required
def envelope_preview(index):
    state = _active_document().data
    ctx = build_envelope_context(state, _recipient(state, index))
    ctx["autoprint"] = request.args.get("autoprint") == "1"
    return render_template("envelope.html", **ctx)


@app.get("/envelopes/print-all")
@login_required
def envelopes_print_all():
    state = _active_document().data
    envelopes = [build_envelope_context(state, r) for r in state.get("recipients", [])]
    return render_template(
        "envelopes_all.html", envelopes=envelopes, autoprint=request.args.get("autoprint") == "1"
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
