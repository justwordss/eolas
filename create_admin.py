from app import create_app
from extensions import db
from models import User


app = create_app()

with app.app_context():
    login = "admin"

    existing_admin = User.query.filter_by(login=login).first()

    if existing_admin:
        print("Администратор уже существует.")
    else:
        admin = User(
            full_name="Администратор",
            email="admin@example.com",
            login=login,
            role="admin"
        )
        admin.set_password("admin123")

        db.session.add(admin)
        db.session.commit()

        print("Администратор создан.")
        print("Логин: admin")
        print("Пароль: admin123")