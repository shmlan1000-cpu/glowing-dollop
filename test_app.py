import queue
import unittest
from unittest.mock import patch

import app


class DownloadTests(unittest.TestCase):
    def test_url_validation(self):
        for url in ("https://www.youtube.com/watch?v=abc", "https://youtu.be/abc"):
            self.assertTrue(app.is_youtube_url(url))
        for url in ("", "file:///tmp/video", "https://youtube.com.evil.test/watch?v=abc",
                    "https://youtube.com", "https://[invalid"):
            self.assertFalse(app.is_youtube_url(url))

    @patch("app.yt_dlp.YoutubeDL")
    def test_download_options_and_progress(self, youtube_dl):
        events = queue.Queue()
        app.download_audio("https://youtu.be/abc", "/tmp", events)
        options = youtube_dl.call_args.args[0]
        self.assertTrue(options["noplaylist"])
        self.assertEqual(options["postprocessors"][0]["preferredcodec"], "mp3")
        youtube_dl.return_value.__enter__.return_value.download.assert_called_once_with(
            ["https://youtu.be/abc"]
        )
        self.assertEqual(events.get_nowait()[0], "done")
        options["progress_hooks"][0]({"status": "downloading", "downloaded_bytes": 5, "total_bytes": 10})
        self.assertIn("50%", events.get_nowait()[1])

    @patch("app.yt_dlp.YoutubeDL", side_effect=RuntimeError("download failed"))
    def test_download_error(self, youtube_dl):
        events = queue.Queue()
        app.download_audio("https://youtu.be/abc", "/tmp", events)
        self.assertEqual(events.get_nowait(), ("error", "download failed"))


if __name__ == "__main__":
    unittest.main()
