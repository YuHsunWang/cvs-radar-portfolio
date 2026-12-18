"""List photo candidates for products that have no image yet.

Opens each product's PTT article, because data/posts.jsonl keeps only the
review field and authors often put photos above or below it. Every non-PTT
link in the article body is listed, including photo pages (postimg.cc) and
short links (myppt.cc); the reviewer opens them.

Writes a review queue only. It never touches data/labels/product_images.csv, so
nothing goes live without a review (owner decision 2026-11-04/11-17: picks
can show the wrong item, be sideways, or be a shared photo).

Every queued product reaches the reviewer, even one whose articles hold no
link: it gets one row with an empty image_url, so "no photo" is a recorded
decision rather than a product nobody saw (owner decision 2026-12-14, after
131 image-less products turned out to have no review record at all). A product
the reviewer skipped, listed in data/labels/image_review_skips.csv, comes back
only when a newer article about it appears, or with --recheck-skipped.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

URL_RE = re.compile(r"https?://[^\s\"'<>()（）]+")
CACHE = Path.home() / ".cache" / "cvs-radar"
DEFAULT_OUT = CACHE / "image-candidates.csv"
DEFAULT_SKIPS = Path("data/labels/image_review_skips.csv")
SKIP_FIELDS = ["product_id", "checked_at", "reason"]
NO_LINKS = "（文章裡沒有圖片連結）"
LINK_CACHE = CACHE / "ptt-article-links.json"


def article_links(text: str) -> list[tuple[str, str]]:
    """Return (url, nearby text) for each non-PTT link in an article body."""
    body = (text or "").rsplit("\n--\n", 1)[0]  # drop the signature
    found = []
    for m in URL_RE.finditer(body):
        url = m.group(0)
        if "ptt.cc" in url or any(url == u for u, _ in found):
            continue
        near = body[max(0, m.start() - 40): m.end() + 40]
        found.append((url, " ".join(near.split())))
    return found


def fetch_body(session, url: str) -> str:
    from bs4 import BeautifulSoup

    from cvs_radar.parser import _body_text_without_pushes

    resp = session.get(url, timeout=10)
    resp.raise_for_status()
    return _body_text_without_pushes(BeautifulSoup(resp.text, "html.parser"))


def load_skips(path: Path | None) -> dict[str, str]:
    """product_id -> date the reviewer last skipped it (YYYY-MM-DD)."""
    if path is None or not path.is_file():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != SKIP_FIELDS:
            raise ValueError(f"{path}: expected columns {SKIP_FIELDS}")
        return {row["product_id"]: row["checked_at"] for row in reader}


def still_skipped(product: dict, skipped: dict[str, str]) -> bool:
    """True while a skipped product has no article newer than the skip."""
    checked = skipped.get(product["id"])
    # A newer article may carry a better photo than the ones already skipped.
    return checked is not None and (product.get("latestDate") or "") <= checked


def todo_products(data_path: Path, manifest_path: Path, skips_path: Path | None = None,
                  recheck_skipped: bool = False) -> list[dict]:
    products = json.loads(data_path.read_text(encoding="utf-8"))["products"]
    with manifest_path.open(encoding="utf-8-sig", newline="") as f:
        decided = {row["product_id"] for row in csv.DictReader(f)}
    skipped = {} if recheck_skipped else load_skips(skips_path)
    return [p for p in products
            if not p.get("image") and p["id"] not in decided and not still_skipped(p, skipped)]


def collect(todo: list[dict], links_for) -> list[dict]:
    """Candidate rows; links_for returns None when an article could not be read."""
    rows = []
    for p in todo:
        found = unread = 0
        for post_url in p.get("postUrls") or []:
            links = links_for(post_url)
            if links is None:
                unread += 1
                continue
            for url, near in links:
                rows.append({"product_id": p["id"], "post_url": post_url,
                             "image_url": url, "nearby_text": near})
                found += 1
        if not found and not unread and p.get("postUrls"):
            # Still queue it, so the reviewer records why it has no photo.
            rows.append({"product_id": p["id"], "post_url": p["postUrls"][0],
                         "image_url": "", "nearby_text": NO_LINKS})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, default=Path("web/public/data.json"))
    ap.add_argument("--manifest", type=Path, default=Path("data/labels/product_images.csv"))
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--skips", type=Path, default=DEFAULT_SKIPS)
    ap.add_argument("--recheck-skipped", action="store_true",
                    help="queue skipped products again even without a newer article")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between PTT requests")
    args = ap.parse_args()

    import requests

    from cvs_radar.config import CRAWL

    session = requests.Session()
    session.headers["User-Agent"] = str(CRAWL["user_agent"])
    session.cookies.set("over18", "1", domain="www.ptt.cc")
    try:
        cache = json.loads(LINK_CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    failed = 0

    def links_for(post_url: str) -> list:
        nonlocal failed
        if post_url not in cache:  # articles rarely change; fetch each once
            try:
                cache[post_url] = article_links(fetch_body(session, post_url))
            except requests.RequestException:
                failed += 1
                return None
            time.sleep(args.delay)
        return cache[post_url]

    rows = collect(todo_products(args.data, args.manifest, args.skips, args.recheck_skipped), links_for)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    LINK_CACHE.parent.mkdir(parents=True, exist_ok=True)
    LINK_CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    with args.out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["product_id", "post_url", "image_url", "nearby_text"])
        w.writeheader()
        w.writerows(rows)
    no_links = sum(1 for r in rows if not r["image_url"])
    print(f"image candidates: {len({r['product_id'] for r in rows})} products, "
          f"{len(rows) - no_links} links, {no_links} without links, "
          f"{failed} articles failed -> {args.out}")


if __name__ == "__main__":
    main()
