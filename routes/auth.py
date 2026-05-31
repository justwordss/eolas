import re

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user

from app import db
from models import User


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("student.dashboard"))

    form_data = {
        "full_name": "",
        "email": "",
        "login": ""
    }

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        login = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        password_confirm = request.form.get("password_confirm", "")

        form_data = {
            "full_name": full_name,
            "email": email,
            "login": login
        }

        if not full_name or not email or not login or not password or not password_confirm:
            flash("Заполните все обязательные поля.", "danger")
            return render_template("auth/register.html", form_data=form_data)

        if len(full_name) > 50:
            flash("ФИО не должно превышать 50 символов.", "danger")
            return render_template("auth/register.html", form_data=form_data)

        if len(email) > 60:
            flash("Email не должен превышать 60 символов.", "danger")
            return render_template("auth/register.html", form_data=form_data)

        if len(login) > 20:
            flash("Логин не должен превышать 20 символов.", "danger")
            return render_template("auth/register.html", form_data=form_data)

        email_pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

        if not re.match(email_pattern, email):
            flash("Введите корректный адрес электронной почты.", "danger")
            return render_template("auth/register.html", form_data=form_data)

        if len(password) < 6:
            flash("Пароль должен содержать не менее 6 символов.", "danger")
            return render_template("auth/register.html", form_data=form_data)

        if " " in login:
            flash("Логин не должен содержать пробелы.", "danger")
            return render_template("auth/register.html", form_data=form_data)

        login_pattern = r"^[A-Za-z0-9_-]+$"

        if not re.match(login_pattern, login):
            flash("Логин может содержать только латинские буквы, цифры, знак подчёркивания и дефис.", "danger")
            return render_template("auth/register.html", form_data=form_data)

        if password != password_confirm:
            flash("Пароли не совпадают.", "danger")
            return render_template("auth/register.html", form_data=form_data)

        existing_user = User.query.filter(
            (User.email == email) | (User.login == login)
        ).first()

        if existing_user:
            flash("Пользователь с таким email или логином уже существует.", "danger")
            return render_template("auth/register.html", form_data=form_data)

        user = User(
            full_name=full_name,
            email=email,
            login=login,
            role="student"
        )
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        flash("Регистрация успешно завершена. Теперь войдите в систему.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form_data=form_data)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        if current_user.role in ["admin", "teacher"]:
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("student.dashboard"))

    if request.method == "POST":
        login_value = request.form.get("login", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(login=login_value).first()

        if user is None or not user.check_password(password):
            flash("Неверный логин или пароль.", "danger")
            return render_template(
                "auth/login.html",
                login_value=login_value
            )

        login_user(user)
        flash("Вы успешно вошли в систему.", "success")

        if user.role in ["admin", "teacher"]:
            return redirect(url_for("admin.dashboard"))

        return redirect(url_for("student.dashboard"))

    return render_template("auth/login.html", login_value="")

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Вы вышли из системы.", "info")
    return redirect(url_for("index"))