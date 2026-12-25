import bcrypt

from . import db

MAX_PASSWORD_BYTES = 72  # bcrypt refuses anything longer
UNKNOWN_USER_HASH = bcrypt.hashpw(b'no such user', bcrypt.gensalt(12))

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='user')  # 'user' or 'admin'
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    def __init__(self, username, email, password, role='user'):
        self.username = username
        self.email = email
        self.set_password(password)
        self.role = role

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(12)).decode('utf-8')

    @staticmethod
    def password_matches(user, password):
        """Takes as long for an unknown user as for a wrong password, so timing reveals no usernames."""
        password_bytes = password.encode('utf-8')
        if len(password_bytes) > MAX_PASSWORD_BYTES:
            return False
        stored_hash = user.password_hash.encode('utf-8') if user else UNKNOWN_USER_HASH
        return bcrypt.checkpw(password_bytes, stored_hash) and user is not None

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
