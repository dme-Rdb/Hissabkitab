"""
scripts/create_admin.py
Bootstraps the first admin account (the users table starts empty, so there's
no other way to log in the first time).

Usage:
    export GCP_PROJECT_ID=your-project
    export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
    python scripts/create_admin.py admin@yourcompany.com "StrongPass123" "Admin Name"
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from auth import create_user, find_user_by_email


def main():
    if len(sys.argv) < 3:
        print("Usage: python scripts/create_admin.py <email> <password> [name]")
        sys.exit(1)
    email, password = sys.argv[1], sys.argv[2]
    name = sys.argv[3] if len(sys.argv) > 3 else email

    app = create_app()
    with app.app_context():
        if find_user_by_email(email):
            print(f"A user with email {email} already exists.")
            sys.exit(1)
        create_user(email, password, name, role="admin")
        print(f"Admin user created: {email}")


if __name__ == "__main__":
    main()
