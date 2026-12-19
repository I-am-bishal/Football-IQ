"""Create an administrator (or promote an existing user). Self-registration can never create admins.

    python -m scripts.create_admin --email you@example.com --name "Your Name"
    ADMIN_PASSWORD=... python -m scripts.create_admin --email you@example.com --name "Your Name"

The password is read from $ADMIN_PASSWORD or prompted for; it is never accepted as a CLI argument
(arguments are visible in process listings and shell history).
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys

from pydantic import ValidationError
from sqlalchemy import select

from app.core.security import hash_password
from app.database import SessionLocal
from app.models import Role, User
from app.schemas.auth import RegisterRequest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True, help="display name")
    args = parser.parse_args()

    password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Password: ")
    try:
        data = RegisterRequest(email=args.email, password=password, display_name=args.name)
    except ValidationError as exc:
        raise SystemExit("Invalid input: " + "; ".join(e["msg"].removeprefix("Value error, ") for e in exc.errors()))

    with SessionLocal() as db:
        email = str(data.email).lower()
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            db.add(User(email=email, display_name=data.display_name, password_hash=hash_password(password), role=Role.ADMIN.value))
            action = "Created administrator"
        else:
            user.role = Role.ADMIN.value
            user.is_active = True
            user.password_hash = hash_password(password)
            action = "Promoted existing user to administrator (password reset)"
        db.commit()
    print(f"{action}: {email}")


if __name__ == "__main__":
    sys.exit(main())
