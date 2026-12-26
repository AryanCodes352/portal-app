import asyncio
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException, UploadFile
from fastapi.testclient import TestClient

from core.database import Database
from dashboard.app import create_dashboard_app

URL = "/api/rubric/upload-and-audit"


class RubricUploadFilenameTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.submissions = self.root / "a" / "b" / "submissions"
        for patcher in (
            patch("engine.rubric_auditor.SUBMISSIONS_DIR", self.submissions),
            patch.dict("os.environ", {"GEMINI_API_KEY": ""}),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.app = create_dashboard_app(Database(str(self.root / "test.db")))

    def upload(self, filename):
        # Written by hand, because HTTP clients clean up or drop unusual names.
        body = (
            b'--x\r\nContent-Disposition: form-data; name="draft_file"; filename="'
            + filename.encode()
            + b'"\r\nContent-Type: text/plain\r\n\r\nIntroduction: example\r\n--x--\r\n'
        )
        client = TestClient(self.app, raise_server_exceptions=False)
        return client.post(URL, content=body, headers={"Content-Type": "multipart/form-data; boundary=x"})

    def files(self):
        return sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*.txt"))

    def test_folders_in_the_name_are_dropped(self):
        for filename in (r"..\..\draft.txt", "../../draft.txt", r"C:\work\draft.txt", "draft.txt"):
            with self.subTest(filename=filename):
                response = self.upload(filename)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.files(), ["a/b/submissions/draft.txt"])

    def test_name_without_a_file_part_is_refused(self):
        for filename in ("", ".", "..", "drafts/..", "../"):
            with self.subTest(filename=filename):
                self.assertEqual(self.upload(filename).status_code, 400)
        self.assertEqual(self.files(), [])

    def test_missing_name_is_refused(self):
        endpoint = next(r.endpoint for r in self.app.routes if getattr(r, "path", "") == URL)
        with self.assertRaises(HTTPException) as caught:
            asyncio.run(endpoint(draft_file=UploadFile(io.BytesIO(b"example"), filename=None)))
        self.assertEqual(caught.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
