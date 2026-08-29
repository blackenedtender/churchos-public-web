"""One-time script to create (or reset the password for) an FSBFMC admin account.

There is no public sign-up route on purpose — accounts are created here,
by whoever has access to the database, not from the web.

Run locally, pointed at the real database via the DATABASE_URL env var
(the same value the `neon` Vercel storage integration sets):

    DATABASE_URL=postgres://...  python scripts/seed_admin.py you@example.org "Your Name"

With no DATABASE_URL set, this creates the account in the local SQLite
fallback (data/local.db) instead — useful for testing the login flow
before a real database is provisioned.

Prompts for the password interactively so it never ends up in shell
history or process-list output. Safe to re-run: updates the password if
the email already exists instead of erroring.
"""
from __future__ import annotations

import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app  # noqa: E402
from models import User, db  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/seed_admin.py <email> [name]")
        raise SystemExit(1)
    email = sys.argv[1].strip().lower()
    name = sys.argv[2] if len(sys.argv) > 2 else email

    password = getpass.getpass("Password for this account: ")
    confirm = getpass.getpass("Confirm password: ")
    if not password:
        print("Password cannot be empty.")
        raise SystemExit(1)
    if password != confirm:
        print("Passwords did not match.")
        raise SystemExit(1)

    with app.app_context():
        user = User.query.filter_by(email=email).first()
        if user is None:
            user = User(email=email, name=name, role="admin")
            db.session.add(user)
            action = "Created"
        else:
            action = "Updated"
        user.name = name
        user.password_hash = generate_password_hash(password)
        db.session.commit()
        print(f"{action}: {email} can now sign in.")


if __name__ == "__main__":
    main()
