"""Create the admin and staff accounts, or reset their passwords if they already exist."""
from app import create_app
from config import require_env
from models import User, db
from models.user import MAX_PASSWORD_BYTES

ACCOUNTS = [
    ("admin", "admin@example.com", "admin", "ADMIN_PASSWORD"),
    ("user", "user@example.com", "user", "STAFF_PASSWORD"),
]


def seed_users():
    for username, email, role, variable in ACCOUNTS:
        password = require_env(variable, min_length=12)
        if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
            raise RuntimeError(f"{variable} must be at most {MAX_PASSWORD_BYTES} bytes long.")
        user = User.query.filter_by(username=username).first()
        if user:
            user.set_password(password)
        else:
            db.session.add(User(username=username, email=email, password=password, role=role))
    db.session.commit()


if __name__ == "__main__":
    with create_app().app_context():
        seed_users()
    print("Users seeded successfully.")
