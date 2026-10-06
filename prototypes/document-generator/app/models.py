"""Database models for the FSBFMC document generator.

Two tables, on purpose — this app has one real relationship (a document was
last touched by a user) and no need for anything heavier than SQLAlchemy's
own `create_all()` at process start (see app.py). If this grows into more
document kinds or real member data, that's the point to bring in Alembic
migrations; for two tables it would be pure overhead.
"""
from __future__ import annotations

from datetime import datetime, timezone

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    name = db.Column(db.String(255), nullable=False, default="")
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default="staff")
    created_at = db.Column(db.DateTime(timezone=True), default=_now)


class Document(db.Model):
    """One saved merge-data record: church + roster + event + recipients.

    `data` holds the same JSON shape as the old data/state.json file — this
    table replaces that file as the source of truth; the file now only
    supplies the blank seed template for a brand-new draft.
    """
    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    kind = db.Column(db.String(50), nullable=False, default="invitation")
    name = db.Column(db.String(255), nullable=False, default="Untitled draft")
    data = db.Column(db.JSON, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=_now)
    updated_at = db.Column(db.DateTime(timezone=True), default=_now, onupdate=_now)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by = db.relationship("User")
