from functools import wraps
from flask import abort
from flask_login import current_user, login_required


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            if current_user.role == 'examiner' and not current_user.is_approved_examiner:
                abort(403)
            return f(*args, **kwargs)
        return wrapper
    return decorator