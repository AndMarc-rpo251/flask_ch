"""Тонкая обёртка над PyMySQL для таблиц users и classes."""
import pymysql
import pymysql.cursors


class Database:
    def __init__(self, host, user, password, database):
        self.connection = pymysql.connect(
            host=host,
            user=user,
            password=password,
            database=database,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
        )

    def _write(self, sql, params):
        with self.connection.cursor() as cursor:
            cursor.execute(sql, params)
        self.connection.commit()

    def _read(self, sql, params=(), one=False):
        with self.connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone() if one else cursor.fetchall()

    def insert_users(self, email, password):
        self._write("INSERT INTO users (email, password) VALUES (%s, %s)", (email, password))

    def insert_classes(self, places1, places2):
        self._write(
            "INSERT INTO classes (class_name, places) VALUES (%s, %s)", (places1, places2)
        )

    def select_classes(self):
        return self._read("SELECT * FROM classes")

    def select_users(self, email):
        return self._read("SELECT * FROM users WHERE email = %s", (email,), one=True)
