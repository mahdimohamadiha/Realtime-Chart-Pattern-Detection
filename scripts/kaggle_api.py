#!/usr/bin/env python
"""Minimal Kaggle REST client (the official CLI cannot be used here: auth is injected by a proxy).

    python scripts/kaggle_api.py push  SCRIPT.py --slug my-kernel [--gpu] [--internet] [--dataset user/ds ...]
    python scripts/kaggle_api.py wait  user/my-kernel
    python scripts/kaggle_api.py output user/my-kernel --out runs/kaggle/my-kernel
    python scripts/kaggle_api.py dataset-create DIR --slug my-data --title "My data"   (uploads every file in DIR)

Credentials: none are read here; in the Claude Code cloud environment the proxy adds the Kaggle token to
requests for www.kaggle.com. Elsewhere set KAGGLE_API_TOKEN (sent as Bearer).
"""
import argparse, json, os, sys, time, urllib.request, urllib.error
from pathlib import Path

BASE = "https://www.kaggle.com/api/v1"


def _headers(extra=None):
    h = {"Content-Type": "application/json", "User-Agent": "rtcpd-kaggle-client"}
    if os.environ.get("KAGGLE_API_TOKEN"):
        h["Authorization"] = "Bearer " + os.environ["KAGGLE_API_TOKEN"]
    h.update(extra or {})
    return h


def call(method, path, body=None, params=None, raw=None, headers=None, absolute=False):
    url = path if absolute else BASE + path
    if params:
        url += "?" + "&".join(f"{k}={urllib.request.quote(str(v))}" for k, v in params.items())
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method, headers=headers or _headers())
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            txt = r.read()
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} {method} {url}\n{e.read().decode(errors='replace')[:800]}")
    try:
        return json.loads(txt)
    except ValueError:
        return txt


def me() -> str:
    r = call("GET", "/datasets/list", params={"group": "my", "pageSize": 1})
    if not r:
        raise SystemExit("could not determine the Kaggle user name (no datasets); pass --user")
    return r[0]["ownerRefNullable"]


def push(script, slug, gpu=False, internet=False, datasets=(), private=True, user=None, title=None):
    user = user or me()
    body = {"slug": f"{user}/{slug}", "newTitle": title or slug.replace("-", " "), "text": Path(script).read_text(),
            "language": "python", "kernelType": "script", "isPrivate": private, "enableGpu": gpu,
            "enableTpu": False, "enableInternet": internet, "datasetDataSources": list(datasets),
            "competitionDataSources": [], "kernelDataSources": [], "modelDataSources": [], "categoryIds": []}
    r = call("POST", "/kernels/push", body)
    print(json.dumps(r)[:400])
    if r.get("error"):
        raise SystemExit(r["error"])
    return f"{user}/{slug}"


def status(ref):
    u, s = ref.split("/")
    return call("GET", "/kernels/status", params={"userName": u, "kernelSlug": s})


def wait(ref, poll=20, timeout=3 * 3600):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = status(ref); name = str(st.get("status", st))
        print(f"[{int(time.time() - t0):5d}s] {name} {st.get('failureMessage', '') or ''}", flush=True)
        if any(k in name.lower() for k in ("complete", "error", "cancel")):
            return st
        time.sleep(poll)
    raise SystemExit("timeout")


def output(ref, out):
    u, s = ref.split("/")
    r = call("GET", "/kernels/output", params={"userName": u, "kernelSlug": s})
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    (out / "log.txt").write_text(r.get("log", "") if isinstance(r, dict) else str(r))
    for f in (r.get("files", []) if isinstance(r, dict) else []):
        dst = out / f["fileName"]; dst.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(f["url"], headers={"User-Agent": "rtcpd-kaggle-client"})
        with urllib.request.urlopen(req, timeout=600) as rr, open(dst, "wb") as w:
            w.write(rr.read())
        print("saved", dst)
    print("log ->", out / "log.txt")


def upload_blob(path: Path):
    st = path.stat()
    r = call("POST", "/blobs/upload", {"type": "dataset", "name": path.name, "contentLength": st.st_size,
                                       "lastModifiedEpochSeconds": int(st.st_mtime)})
    call("PUT", r["createUrl"], raw=path.read_bytes(), absolute=True, headers={"Content-Type": "application/octet-stream"})
    return r["token"]


def dataset_create(folder, slug, title, user=None, new_version_notes=None):
    user = user or me()
    files = [{"token": upload_blob(p)} for p in sorted(Path(folder).rglob("*")) if p.is_file()]
    if new_version_notes:
        r = call("POST", f"/datasets/create/version/{user}/{slug}", {"versionNotes": new_version_notes, "files": files, "deleteOldVersions": False})
    else:
        r = call("POST", "/datasets/create/new", {"title": title, "slug": slug, "ownerSlug": user, "licenseName": "unknown",
                                                  "isPrivate": True, "files": files, "description": title, "convertToCsv": False})
    print(json.dumps(r)[:400])


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("push"); p.add_argument("script"); p.add_argument("--slug", required=True)
    p.add_argument("--gpu", action="store_true"); p.add_argument("--internet", action="store_true")
    p.add_argument("--dataset", action="append", default=[]); p.add_argument("--user")
    p = sub.add_parser("wait"); p.add_argument("ref"); p.add_argument("--poll", type=int, default=20)
    p = sub.add_parser("output"); p.add_argument("ref"); p.add_argument("--out", default="runs/kaggle")
    p = sub.add_parser("dataset-create"); p.add_argument("folder"); p.add_argument("--slug", required=True)
    p.add_argument("--title", required=True); p.add_argument("--user"); p.add_argument("--new-version", metavar="NOTES")
    a = ap.parse_args()
    if a.cmd == "push":
        print(push(a.script, a.slug, a.gpu, a.internet, a.dataset, user=a.user))
    elif a.cmd == "wait":
        wait(a.ref, a.poll)
    elif a.cmd == "output":
        output(a.ref, a.out)
    else:
        dataset_create(a.folder, a.slug, a.title, a.user, a.new_version)


if __name__ == "__main__":
    main()
