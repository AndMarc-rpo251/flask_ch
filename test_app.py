import tempfile
import unittest
from pathlib import Path

from main import app, get_db, init_db


def count(table):
    with app.app_context():
        return get_db().execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


class PostsAppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        app.config.update(TESTING=True, DATABASE=str(Path(self.temp.name) / "test.sqlite3"))
        self.client = app.test_client()
        with app.app_context():
            init_db()

    def tearDown(self):
        self.temp.cleanup()

    def register(self, email="one@example.com"):
        return self.client.post(
            "/register", data={"reg_email": email, "reg_pass": "abcdef"}, follow_redirects=True
        )

    def test_posts_tags_likes_and_permissions(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/posts/new").status_code, 302)

        self.register()
        response = self.client.post(
            "/posts/new",
            data={"title": "First post", "content": "Hello!", "tags": "Flask, Python, flask"},
            follow_redirects=True,
        )
        self.assertIn(b"First post", response.data)
        self.assertEqual(count("posts"), 1)
        self.assertEqual(count("post_tags"), 2)

        self.assertIn(b"First post", self.client.get("/?tag=flask").data)
        self.assertNotIn(b"First post", self.client.get("/?tag=other").data)

        self.client.post("/posts/1/like")
        self.assertEqual(count("likes"), 1)
        self.client.post("/posts/1/like")
        self.assertEqual(count("likes"), 0)
        self.client.post("/posts/1/like")

        self.client.post("/logout")
        self.register("two@example.com")
        self.assertEqual(self.client.post("/posts/1/delete").status_code, 403)
        self.assertEqual(
            self.client.post("/posts/1/edit", data={"title": "X", "content": "Y"}).status_code, 403
        )

        self.client.post("/logout")
        self.client.post("/login", data={"log_name": "one@example.com", "log_pass": "abcdef"})
        self.assertEqual(
            self.client.post(
                "/posts/1/edit",
                data={"title": "Edited", "content": "Updated content", "tags": "newtag"},
            ).status_code,
            302,
        )
        self.assertIn(b"Edited", self.client.get("/?tag=newtag").data)
        self.assertNotIn(b"Edited", self.client.get("/?tag=flask").data)

        self.client.post("/posts/1/delete")
        self.assertEqual(count("posts"), 0)
        self.assertEqual(count("likes"), 0)

    def test_registration_login_and_validation(self):
        self.register()
        self.client.post("/logout")

        response = self.client.post(
            "/login", data={"log_name": "one@example.com", "log_pass": "wrong"}, follow_redirects=True
        )
        self.assertIn("Неверная почта".encode(), response.data)

        response = self.client.post(
            "/login", data={"log_name": "one@example.com", "log_pass": "abcdef"}, follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.client.post("/posts/new", data={"title": "", "content": "A"}).status_code, 200
        )
        self.assertEqual(count("posts"), 0)


if __name__ == "__main__":
    unittest.main()
