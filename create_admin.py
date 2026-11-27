from getpass import getpass
from werkzeug.security import generate_password_hash
from app import app
from models import db, User

with app.app_context():

    # Create or update admin account
    admin = User.query.filter_by(username="admin").first()

    if not admin:
        admin = User(
            username="admin",
            password_hash=generate_password_hash(""),
            role="admin"
        )
        db.session.add(admin)

    admin_password = getpass("Enter admin password: ")
    admin.password_hash = generate_password_hash(admin_password)

    # Create cashier account if it does not exist
    cashier = User.query.filter_by(username="cashier").first()

    if not cashier:
        cashier = User(
            username="cashier",
            password_hash=generate_password_hash("Cashier@123"),
            role="cashier"
        )
        db.session.add(cashier)
        print("Cashier account created successfully!")
    else:
        print("Cashier account already exists.")

    db.session.commit()
    print("Account setup completed!")