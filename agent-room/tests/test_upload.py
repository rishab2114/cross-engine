import os
import unittest

from tests.test_server import ServerTests as Base


class UploadTests(Base):
    def upload(self, path, data=b"hello", **headers):
        from urllib.parse import quote
        return self.call("POST", "/api/upload?p=" + quote(path), data.decode("latin-1"),
                         {"X-Token": "tok", **headers})

    def test_saves_folders_under_uploads(self):
        status, body = self.upload("notes/deep/a b.txt")
        self.assertEqual(status, 200)
        self.assertIn('"uploads/notes/deep/a b.txt"', body)
        self.assertEqual(self.room.read_file("uploads/notes/deep/a b.txt"), "hello")

    def test_never_overwrites(self):
        self.upload("a.txt", b"one")
        self.assertIn("uploads/a (2).txt", self.upload("a.txt", b"two")[1])
        self.assertEqual(self.room.read_file("uploads/a.txt"), "one")

    def test_refuses_escapes_hidden_files_and_bad_token(self):
        for bad in ("../x", "a/../../x", "/etc/x", ".env", "p/.git/config", "a\\..\\b", "", "a//b", "x" * 300):
            self.assertEqual(self.upload(bad)[0], 400, bad)
        self.assertEqual(self.call("POST", "/api/upload?p=a", "x", {"X-Token": "no"})[0], 403)
        self.assertFalse((self.room.workspace / "uploads" / "a").exists())

    def test_refuses_symlinked_folder(self):
        outside = self.room.workspace.parent / "outside"
        outside.mkdir()
        (self.room.workspace / "uploads").mkdir()
        os.symlink(outside, self.room.workspace / "uploads" / "link")
        self.assertEqual(self.upload("link/sub/x.txt")[0], 400)
        self.assertEqual(list(outside.iterdir()), [])

    def test_size_limit(self):
        status, _ = self.call("POST", "/api/upload?p=big", None,
                              {"X-Token": "tok", "Content-Length": str(26_000_000)})
        self.assertEqual(status, 413)

    def test_uploads_listed_first(self):
        many = self.room.workspace / "aaa"
        many.mkdir()
        for i in range(600):
            (many / f"{i}.txt").write_text("x")
        self.upload("mine.txt")
        self.assertIn("uploads/mine.txt", self.room.list_files())


for name in [n for n in vars(Base) if n.startswith("test_")]:
    setattr(UploadTests, name, None)  # already run by test_server
del Base

if __name__ == "__main__":
    unittest.main()
