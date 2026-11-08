import os
from app import create_app
from app.extensions import db
from app.models import User

ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL', 'admin@exam.com')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'Admin@123')

app = create_app()
with app.app_context():
    db.create_all()

    if User.query.filter_by(email=ADMIN_EMAIL).first():
        print(f'Admin already exists: {ADMIN_EMAIL}')
    else:
        admin = User(name='Administrator', email=ADMIN_EMAIL, role='admin')
        admin.set_password(ADMIN_PASSWORD)
        db.session.add(admin)
        db.session.commit()
        print(f'Admin created: {ADMIN_EMAIL}')