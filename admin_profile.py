import os
from app import create_app
from app.extensions import db
from app.models import User

app = create_app()
with app.app_context():
    if User.query.filter_by(role='admin').first():
        print('Admin already exists')
    else:
        admin = User(name='Administrator',email=os.environ.get('ADMIN_EMAIL', 'admin@exam.com'),role='admin')
        admin.set_password(os.environ.get('ADMIN_PASSWORD', 'Admin@123'))
        db.session.add(admin)
        db.session.commit()
        print('Admin created')