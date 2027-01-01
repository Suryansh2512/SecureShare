"""Run with: python -m unittest"""
import io
import re
import unittest
from pathlib import Path

import generate_key  # noqa: F401  makes key.key if it is missing
import app as site


class TestSecureShare(unittest.TestCase):
    def setUp(self):
        self.web = site.app.test_client()
        self.before = set(site.UPLOADS.iterdir())

    def tearDown(self):
        for path in set(site.UPLOADS.iterdir()) - self.before:
            path.unlink()

    def upload(self, name="notes.txt", data=b"my secret notes"):
        page = self.web.post("/upload", data={"file": (io.BytesIO(data), name)}).get_data(as_text=True)
        return re.search(r"/file/[\w-]+", page).group()

    def test_comes_back_the_same(self):
        answer = self.web.get(self.upload())
        self.assertEqual(answer.data, b"my secret notes")
        self.assertIn("notes.txt", answer.headers["Content-Disposition"])

    def test_stored_file_is_not_readable(self):
        stored = site.UPLOADS / self.upload().split("/")[-1]
        self.assertNotIn(b"secret", stored.read_bytes())
        self.assertNotIn(b"notes.txt", stored.read_bytes())

    def test_changed_file_is_refused(self):
        link = self.upload()
        stored = site.UPLOADS / link.split("/")[-1]
        raw = bytearray(stored.read_bytes())
        raw[40] ^= 1
        stored.write_bytes(raw)
        self.assertEqual(self.web.get(link).status_code, 410)

    def test_cannot_leave_the_folder(self):
        link = self.upload(name="../../evil.txt")
        self.assertFalse((Path(site.BASE).parent / "evil.txt").exists())
        self.assertNotIn("..", self.web.get(link).headers["Content-Disposition"])
        for bad in ("../app.py", "..%2fapp.py", "key.key", "x" * 32):
            self.assertEqual(self.web.get("/file/" + bad).status_code, 404)

    def test_empty_and_too_big(self):
        self.assertEqual(self.web.post("/upload", data={}).status_code, 400)
        big = b"x" * (site.MAX_MB * 1024 * 1024 + 1)
        self.assertEqual(self.web.post("/upload", data={"file": (io.BytesIO(big), "b")}).status_code, 413)


if __name__ == "__main__":
    unittest.main()
