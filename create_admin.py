import os
from werkzeug.security import generate_password_hash
from app import app
from models import db, User

with app.app_context():

    # Create database tables if they do not exist
    db.create_all()

    # Get passwords from environment variables
    admin_password = os.environ.get("ADMIN_PASSWORD")
    cashier_password = os.environ.get("CASHIER_PASSWORD")

    if not admin_password or not cashier_password:
        raise ValueError(
            "Set ADMIN_PASSWORD and CASHIER_PASSWORD first."
        )

    # Create or update admin account
    admin = User.query.filter_by(username="admin").first()

    if not admin:
        admin = User(
            username="admin",
            password_hash=generate_password_hash(admin_password),
            role="admin"
        )
        db.session.add(admin)
    else:
        admin.password_hash = generate_password_hash(admin_password)

    # Create or update cashier account
    cashier = User.query.filter_by(username="cashier").first()

    if not cashier:
        cashier = User(
            username="cashier",
            password_hash=generate_password_hash(cashier_password),
            role="cashier"
        )
        db.session.add(cashier)
    else:
        cashier.password_hash = generate_password_hash(cashier_password)

    db.session.commit()

    print("Admin and cashier accounts are ready.")