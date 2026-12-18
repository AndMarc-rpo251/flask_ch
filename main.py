"""Flask Posts: регистрация, посты, теги и лайки (SQLite)."""
import os
import sqlite3
from functools import wraps
from pathlib import Path

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
MAX_TITLE_LEN = 200
MAX_TAGS = 10
MAX_TAG_LEN = 40

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "local-development-change-me")
app.config["DATABASE"] = os.environ.get("APP_DATABASE", str(BASE_DIR / "posts.sqlite3"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    email    TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS posts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    author_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title      TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS tags (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS post_tags (
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tags(id)  ON DELETE CASCADE,
    PRIMARY KEY (post_id, tag_id)
);
CREATE TABLE IF NOT EXISTS likes (
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    PRIMARY KEY (post_id, user_id)
);
"""


# ---------- База данных ----------
def get_db():
    if "db" not in g:
        connection = sqlite3.connect(app.config["DATABASE"])
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    db.commit()


# ---------- Вспомогательные функции ----------
def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Сначала войдите в аккаунт.")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def normalize_tag(value):
    return value.strip().lower().lstrip("#")


def parse_tags(raw):
    """Теги через запятую: без дублей, порядок сохраняется, не более MAX_TAGS."""
    tags = []
    for part in raw.split(","):
        name = normalize_tag(part)
        if name and name[:MAX_TAG_LEN] not in tags:
            tags.append(name[:MAX_TAG_LEN])
    return tags[:MAX_TAGS]


def tag_names(db, post_id):
    rows = db.execute(
        "SELECT t.name FROM tags t JOIN post_tags pt ON pt.tag_id = t.id "
        "WHERE pt.post_id = ? ORDER BY t.name",
        (post_id,),
    )
    return [row["name"] for row in rows]


def save_tags(db, post_id, names):
    db.execute("DELETE FROM post_tags WHERE post_id = ?", (post_id,))
    for name in names:
        db.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (name,))
        tag_id = db.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()["id"]
        db.execute("INSERT INTO post_tags (post_id, tag_id) VALUES (?, ?)", (post_id, tag_id))


def load_posts(tag=None):
    db = get_db()
    query = (
        "SELECT p.id, p.author_id, p.title, p.content, p.created_at, "
        "       u.email AS author_email, "
        "       (SELECT COUNT(*) FROM likes WHERE post_id = p.id) AS like_count, "
        "       EXISTS(SELECT 1 FROM likes WHERE post_id = p.id AND user_id = ?) AS liked "
        "FROM posts p JOIN users u ON u.id = p.author_id "
    )
    params = [session.get("user_id", -1)]
    if tag:
        query += (
            "WHERE EXISTS (SELECT 1 FROM post_tags pt JOIN tags t ON t.id = pt.tag_id "
            "              WHERE pt.post_id = p.id AND t.name = ?) "
        )
        params.append(tag)
    query += "ORDER BY p.id DESC"

    posts = []
    for row in db.execute(query, params).fetchall():
        post = dict(row)
        post["tags"] = tag_names(db, row["id"])
        posts.append(post)
    return posts


def get_own_post_or_abort(post_id):
    """Возвращает пост, если он существует и принадлежит текущему пользователю."""
    post = get_db().execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    if post is None:
        abort(404)
    if post["author_id"] != session["user_id"]:
        abort(403)
    return post


def start_session(user_id, email):
    session.clear()
    session["user_id"] = user_id
    session["email"] = email


def read_post_form():
    return (
        request.form.get("title", "").strip(),
        request.form.get("content", "").strip(),
        parse_tags(request.form.get("tags", "")),
    )


# ---------- Страницы ----------
@app.route("/")
def index():
    tag = normalize_tag(request.args.get("tag", ""))
    return render_template("index.html", posts=load_posts(tag or None), selected_tag=tag)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("reg_email", "").strip().lower()
        password = request.form.get("reg_pass", "")
        domain = email.split("@")[-1]
        if "@" not in email or "." not in domain or not password:
            flash("Укажите корректную почту и пароль.")
        elif len(password) < 6:
            flash("Пароль должен содержать минимум 6 символов.")
        else:
            db = get_db()
            try:
                with db:
                    cursor = db.execute(
                        "INSERT INTO users (email, password) VALUES (?, ?)",
                        (email, generate_password_hash(password)),
                    )
            except sqlite3.IntegrityError:
                flash("Этот email уже зарегистрирован.")
            else:
                start_session(cursor.lastrowid, email)
                return redirect(url_for("index"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("log_name", "").strip().lower()
        password = request.form.get("log_pass", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            start_session(user["id"], user["email"])
            return redirect(url_for("index"))
        flash("Неверная почта или пароль.")
    return render_template("login.html")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/profile")
@login_required
def profile():
    mine = [p for p in load_posts() if p["author_id"] == session["user_id"]]
    return render_template("profile.html", posts=mine)


@app.route("/posts/new", methods=["GET", "POST"])
@login_required
def new_post():
    if request.method == "POST":
        title, content, tags = read_post_form()
        if not title or not content:
            flash("Заполните название и текст поста.")
        elif len(title) > MAX_TITLE_LEN:
            flash("Название не должно превышать 200 символов.")
        else:
            db = get_db()
            with db:
                cursor = db.execute(
                    "INSERT INTO posts (author_id, title, content) VALUES (?, ?, ?)",
                    (session["user_id"], title, content),
                )
                save_tags(db, cursor.lastrowid, tags)
            flash("Пост опубликован.")
            return redirect(url_for("index"))
    return render_template("post_form.html", post=None, tags="")


@app.route("/posts/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    post = get_own_post_or_abort(post_id)
    db = get_db()
    if request.method == "POST":
        title, content, tags = read_post_form()
        if not title or not content or len(title) > MAX_TITLE_LEN:
            flash("Введите название (до 200 символов) и текст.")
        else:
            with db:
                db.execute(
                    "UPDATE posts SET title = ?, content = ? WHERE id = ?",
                    (title, content, post_id),
                )
                save_tags(db, post_id, tags)
            flash("Пост обновлён.")
            return redirect(url_for("index"))
    return render_template("post_form.html", post=post, tags=", ".join(tag_names(db, post_id)))


@app.post("/posts/<int:post_id>/delete")
@login_required
def delete_post(post_id):
    get_own_post_or_abort(post_id)
    db = get_db()
    with db:
        db.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    flash("Пост удалён.")
    return redirect(url_for("index"))


@app.post("/posts/<int:post_id>/like")
@login_required
def toggle_like(post_id):
    db = get_db()
    if db.execute("SELECT 1 FROM posts WHERE id = ?", (post_id,)).fetchone() is None:
        abort(404)
    key = (post_id, session["user_id"])
    with db:
        deleted = db.execute(
            "DELETE FROM likes WHERE post_id = ? AND user_id = ?", key
        ).rowcount
        if not deleted:
            db.execute("INSERT INTO likes (post_id, user_id) VALUES (?, ?)", key)
    back = request.referrer
    if back and back.startswith(request.host_url):
        return redirect(back)
    return redirect(url_for("index"))


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080, debug=True)
