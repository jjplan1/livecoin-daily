"""Publish one post folder to Instagram (carousel) and Threads (single image + text).

Runs inside GitHub Actions. Images are served from this public repo by commit SHA,
so Meta can fetch them from a stable public URL.

Env (GitHub Secrets):
    IG_USER_ID, IG_ACCESS_TOKEN            Instagram API with Instagram Login (business/creator account)
    THREADS_USER_ID, THREADS_ACCESS_TOKEN  Threads API
Env (set by the workflow):
    POST_DIR    e.g. posts/2026-12-17-1239
    REPO        e.g. jjplan1/livecoin-daily
    COMMIT_SHA  the commit that contains the images
Optional:
    IG_GRAPH_VERSION (default v23.0), THREADS_VERSION (default v1.0)
    ONLY = "instagram" | "threads" to publish to one platform
"""
import json
import os
import pathlib
import sys
import time

import requests

IG_BASE = f"https://graph.instagram.com/{os.environ.get('IG_GRAPH_VERSION', 'v23.0')}"
TH_BASE = f"https://graph.threads.net/{os.environ.get('THREADS_VERSION', 'v1.0')}"


def die(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def call(method, url, **params):
    r = requests.request(method, url, params=params, timeout=60)
    try:
        data = r.json()
    except ValueError:
        data = {"raw": r.text}
    if r.status_code >= 400 or "error" in data:
        # Never print the token.
        safe = {k: v for k, v in params.items() if k != "access_token"}
        die(f"{method} {url.split('?')[0]} -> {r.status_code} {data} params={safe}")
    return data


def wait_ready(base, container_id, token, field="status_code", tries=30):
    for _ in range(tries):
        st = call("GET", f"{base}/{container_id}", fields=field, access_token=token).get(field)
        if st in ("FINISHED", "PUBLISHED"):
            return
        if st in ("ERROR", "EXPIRED"):
            die(f"container {container_id} status {st}")
        time.sleep(5)
    die(f"container {container_id} not ready in time")


def image_url(repo, sha, post_dir, name):
    return f"https://raw.githubusercontent.com/{repo}/{sha}/{post_dir}/{name}"


def publish_instagram(content, repo, sha, post_dir):
    uid = os.environ["IG_USER_ID"]
    tok = os.environ["IG_ACCESS_TOKEN"]
    n = len(content["cards"])
    children = []
    for i in range(1, n + 1):
        c = call("POST", f"{IG_BASE}/{uid}/media",
                 image_url=image_url(repo, sha, post_dir, f"card_{i}.jpg"),
                 is_carousel_item="true", access_token=tok)
        children.append(c["id"])
    for cid in children:
        wait_ready(IG_BASE, cid, tok)
    car = call("POST", f"{IG_BASE}/{uid}/media", media_type="CAROUSEL",
               children=",".join(children), caption=content["instagram"]["caption"], access_token=tok)
    wait_ready(IG_BASE, car["id"], tok)
    pub = call("POST", f"{IG_BASE}/{uid}/media_publish", creation_id=car["id"], access_token=tok)
    print(f"instagram published: {pub['id']}")
    return pub["id"]


def publish_threads(content, repo, sha, post_dir):
    uid = os.environ["THREADS_USER_ID"]
    tok = os.environ["THREADS_ACCESS_TOKEN"]
    th = content["threads"]
    if len(th["text"]) > 500:
        die("threads text is over 500 characters")
    c = call("POST", f"{TH_BASE}/{uid}/threads", media_type="IMAGE",
             image_url=image_url(repo, sha, post_dir, f"card_{th.get('image_card', 1)}.jpg"),
             text=th["text"], access_token=tok)
    wait_ready(TH_BASE, c["id"], tok, field="status")
    pub = call("POST", f"{TH_BASE}/{uid}/threads_publish", creation_id=c["id"], access_token=tok)
    print(f"threads published: {pub['id']}")
    return pub["id"]


def main():
    post_dir = os.environ["POST_DIR"].strip("/")
    repo = os.environ["REPO"]
    sha = os.environ["COMMIT_SHA"]
    only = os.environ.get("ONLY", "").strip()
    folder = pathlib.Path(post_dir)
    content = json.loads((folder / "content.json").read_text(encoding="utf-8"))
    if content.get("status") != "ready":
        print(f"status is {content.get('status')!r}, not 'ready' — nothing to publish")
        return
    done_path = folder / "published.json"
    done = json.loads(done_path.read_text(encoding="utf-8")) if done_path.exists() else {}
    if only in ("", "instagram") and "instagram" not in done:
        done["instagram"] = publish_instagram(content, repo, sha, post_dir)
        done_path.write_text(json.dumps(done, ensure_ascii=False, indent=2), encoding="utf-8")
    if only in ("", "threads") and "threads" not in done and content.get("threads"):
        done["threads"] = publish_threads(content, repo, sha, post_dir)
        done_path.write_text(json.dumps(done, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(done))


if __name__ == "__main__":
    main()
