"""Hugging Face download, tested against a tiny local server that imitates the Hugging Face HTTP API."""

import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pandas as pd

from pattern_detection import hf_data
from pattern_detection.cli import main as cli_main
from test_pipeline import write_synthetic_csv

TOKEN = "hf_test_token"


def make_handler(files):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, body=b"", headers=()):
            self.send_response(code)
            for k, v in headers:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Authorization") != f"Bearer {TOKEN}":
                return self._send(401)
            if self.path.startswith("/api/datasets/user/crypto/tree/main"):
                if "page=2" in self.path:  # second page of the listing
                    items, link = list(files)[1:], ()
                else:
                    items = list(files)[:1] + ["README.md"]
                    link = (("Link", f'<http://127.0.0.1:{self.server.server_port}'
                                     '/api/datasets/user/crypto/tree/main?recursive=true&page=2>; rel="next"'),)
                body = [{"type": "file", "path": p, "size": len(files.get(p, b"x"))} for p in items]
                return self._send(200, json.dumps(body).encode(), (("Content-Type", "application/json"), *link))
            prefix = "/datasets/user/crypto/resolve/main/"
            if self.path.startswith(prefix):
                data = files.get(self.path[len(prefix):])
                return self._send(200, data) if data is not None else self._send(404)
            self._send(404)

    return Handler


class HuggingFaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        names = ["sub/BTCUSD_15M.csv", "GBPJPY_4H.csv"]
        for n, freq, seed in zip(names, ["15min", "4h"], [0, 1]):
            p = self.tmp / "src" / n
            p.parent.mkdir(parents=True, exist_ok=True)
            write_synthetic_csv(p, freq=freq, seed=seed)
        self.files = {n: (self.tmp / "src" / n).read_bytes() for n in names}
        self.server = HTTPServer(("127.0.0.1", 0), make_handler(self.files))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self._old = hf_data.ENDPOINT
        hf_data.ENDPOINT = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        hf_data.ENDPOINT = self._old
        self.server.shutdown()

    def test_lists_all_pages_and_only_csv(self):
        found = hf_data.list_repo_csvs("user/crypto", TOKEN)
        self.assertEqual([p for p, _ in found], sorted(self.files))

    def test_download_and_skip_existing(self):
        dest = self.tmp / "dl"
        paths = hf_data.download_hf_csvs("user/crypto", dest, TOKEN, progress=None)
        self.assertEqual(sorted(p.relative_to(dest).as_posix() for p in paths), sorted(self.files))
        self.assertEqual((dest / "GBPJPY_4H.csv").read_bytes(), self.files["GBPJPY_4H.csv"])
        mtime = (dest / "GBPJPY_4H.csv").stat().st_mtime_ns
        hf_data.download_hf_csvs("user/crypto", dest, TOKEN, progress=None)
        self.assertEqual((dest / "GBPJPY_4H.csv").stat().st_mtime_ns, mtime)

    def test_wrong_token_gives_clear_error(self):
        with self.assertRaises(RuntimeError) as ctx:
            hf_data.download_hf_csvs("user/crypto", self.tmp / "x", "wrong", progress=None)
        self.assertIn("token", str(ctx.exception))

    def test_token_from_environment(self):
        old = os.environ.get("HF_TOKEN")
        os.environ["HF_TOKEN"] = TOKEN
        try:
            self.assertEqual(hf_data.resolve_token(), TOKEN)
            self.assertEqual(len(hf_data.download_hf_csvs("user/crypto", self.tmp / "e", progress=None)), 2)
        finally:
            os.environ.pop("HF_TOKEN") if old is None else os.environ.__setitem__("HF_TOKEN", old)

    def test_cli_runs_from_hugging_face(self):
        out = self.tmp / "out"
        os.environ["HF_TOKEN"] = TOKEN
        try:
            cli_main(["double_bottom", "--hf-repo", "user/crypto", "--output-dir", str(out), "--quiet",
                      "--set", "min_score=0", "--set", "prominence_atr=0.5"])
        finally:
            os.environ.pop("HF_TOKEN")
        files = list((out / "double_bottom_patterns_csv").glob("0001_*.csv"))   # CSVs have their own folder
        self.assertTrue(files)
        self.assertTrue(list((out / "double_bottom_patterns").glob("0001_*.png")))
        self.assertFalse(list((out / "double_bottom_patterns").glob("*.csv")))
        self.assertEqual(list(pd.read_csv(files[0]).columns)[:2], ["Datetime", "Open"])
        self.assertTrue((out / "hf_csv" / "user__crypto" / "sub" / "BTCUSD_15M.csv").exists())


if __name__ == "__main__":
    unittest.main()
