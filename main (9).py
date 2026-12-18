"""Flask Blog: регистрация и вход, пользователи хранятся в MySQL."""
import os

from flask import Flask, render_template, request
from werkzeug.security import check_password_hash, generate_password_hash

from databases import Database

HASH_PREFIXES = ("scrypt:", "pbkdf2:")


def password_matches(stored, given):
    """Поддерживает и новые хеши, и старые пароли в открытом виде."""
    if stored.startswith(HASH_PREFIXES):
        return check_password_hash(stored, given)
    return stored == given


def create_app(db):
    app = Flask(__name__)

    def profile_page(email):
        return render_template("profile.html", class_name=email, places=None, error=None)

    @app.route("/", methods=["GET"])
    def index():
        return render_template("index.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "GET":
            return render_template("register.html")

        email = request.form.get("reg_email", "").strip()
        password = request.form.get("reg_pass", "")
        if not email or not password:
            return render_template("register.html", error="Заполните все поля")

        try:
            db.insert_users(email, generate_password_hash(password))
        except Exception:
            return render_template(
                "register.html", error="Не удалось зарегистрироваться. Проверьте данные."
            )
        return profile_page(email)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "GET":
            return render_template("login.html")

        email = request.form.get("log_name", "").strip()
        password = request.form.get("log_pass", "")
        if not email or not password:
            return render_template("login.html", error="Введите почту и пароль")

        user = db.select_users(email)
        if user and password_matches(user.get("password", ""), password):
            return profile_page(email)
        return render_template("login.html", error="Неверная почта или пароль")

    return app


if __name__ == "__main__":
    database = Database(
        os.getenv("DB_HOST", "localhost"),
        os.getenv("DB_USER", "root"),
        os.getenv("DB_PASSWORD", "admin"),
        os.getenv("DB_NAME", "academy"),
    )
    create_app(database).run(host="127.0.0.1", port=8080, debug=False)
