"""Download the input CSV files from a Hugging Face repository.

Only the standard library is used (no ``huggingface_hub`` needed). The access token is NEVER stored in the code;
it is read from the environment variable ``HF_TOKEN`` (or ``HUGGINGFACE_HUB_TOKEN``), or passed with ``--hf-token``.

    export HF_TOKEN=hf_xxx                      # Windows PowerShell: $env:HF_TOKEN="hf_xxx"
    python -m pattern_detection all --hf-repo <user>/<dataset-name>

Files already downloaded (same relative path and size) are not downloaded again.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

__all__ = ["resolve_token", "list_repo_csvs", "download_hf_csvs"]

ENDPOINT = "https://huggingface.co"


def resolve_token(token=None):
    """Explicit token > HF_TOKEN > HUGGINGFACE_HUB_TOKEN > token saved by ``huggingface-cli login`` (or None)."""
    token = token or os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN")
    if not token:
        saved = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "token"
        if saved.is_file():
            token = saved.read_text(encoding="utf-8").strip()
    return token or None


def _open(url, token):
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"} if token else {})
    try:
        return urllib.request.urlopen(request, timeout=120)
    except urllib.error.HTTPError as err:
        hints = {
            401: "the token is missing or invalid",
            403: "the token has no access to this repository",
            404: "repository or file not found (check --hf-repo / --hf-repo-type; private repos answer 404 "
                 "without a valid token)",
        }
        raise RuntimeError(f"Hugging Face request failed ({err.code}: {hints.get(err.code, err.reason)}): {url}") from None
    except urllib.error.URLError as err:
        raise RuntimeError(f"Cannot reach Hugging Face ({err.reason}): {url}") from None


def list_repo_csvs(repo_id, token=None, repo_type="dataset", revision="main"):
    """Return [(path_in_repo, size_in_bytes)] of every CSV file in the repository (all folders, paginated)."""
    prefix = {"dataset": "datasets", "model": "models", "space": "spaces"}[repo_type]
    url = (f"{ENDPOINT}/api/{prefix}/{repo_id}/tree/{urllib.parse.quote(revision, safe='')}"
           "?recursive=true&expand=false")
    files = []
    while url:
        with _open(url, token) as resp:
            entries = json.load(resp)
            link = resp.headers.get("Link", "")
        files += [(e["path"], int(e.get("size", 0))) for e in entries
                  if e.get("type") == "file" and e["path"].lower().endswith(".csv")]
        match = re.search(r'<([^>]+)>;\s*rel="next"', link)
        url = match.group(1) if match else None
    return sorted(files)


def download_hf_csvs(repo_id, dest_dir, token=None, repo_type="dataset", revision="main", progress=print):
    """Download all CSV files of the repository into `dest_dir` (keeping the folder structure); return the paths."""
    token = resolve_token(token)
    dest_dir = Path(dest_dir).expanduser()
    entries = list_repo_csvs(repo_id, token, repo_type, revision)
    if not entries:
        raise FileNotFoundError(f"No CSV files found in Hugging Face {repo_type} '{repo_id}' (revision '{revision}').")
    prefix = {"dataset": "datasets/", "model": "", "space": "spaces/"}[repo_type]
    out = []
    for i, (path, size) in enumerate(entries, 1):
        target = dest_dir / path
        if not target.resolve().is_relative_to(dest_dir.resolve()):
            raise ValueError(f"Refusing unsafe file path from repository: {path}")
        out.append(target)
        if target.is_file() and target.stat().st_size == size:
            continue  # already downloaded by an earlier run
        if progress:
            progress(f"  [{i}/{len(entries)}] downloading {path} ({size / 1e6:.1f} MB)")
        target.parent.mkdir(parents=True, exist_ok=True)
        url = f"{ENDPOINT}/{prefix}{repo_id}/resolve/{urllib.parse.quote(revision, safe='')}/{urllib.parse.quote(path)}"
        part = target.with_name(target.name + ".part")
        with _open(url, token) as resp, open(part, "wb") as fh:
            while chunk := resp.read(1 << 20):
                fh.write(chunk)
        part.replace(target)
    return out
