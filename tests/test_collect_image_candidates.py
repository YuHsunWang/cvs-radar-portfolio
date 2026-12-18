import csv
import json

from scripts.collect_image_candidates import NO_LINKS, article_links, collect, todo_products


def test_article_links_keeps_photo_pages_and_short_links_but_not_ptt_or_signature():
    # Why: 2026-11-18 posts had photos as postimg.cc pages and myppt.cc short
    # links, which the old image-extension filter dropped.
    text = (
        "圖 https://i.meee.com.tw/a.jpg\n頁 https://postimg.cc/gnNQRr1D\n"
        "短 https://myppt.cc/P171U\n文 https://www.ptt.cc/bbs/CVS/x.html\n"
        "--\n部落格 https://blog.example/me\n"
    )
    assert [u for u, _ in article_links(text)] == [
        "https://i.meee.com.tw/a.jpg", "https://postimg.cc/gnNQRr1D", "https://myppt.cc/P171U",
    ]


def test_todo_skips_products_with_image_or_a_manifest_decision(tmp_path):
    # Why: a product someone already reviewed (even a removal row) must not
    # come back into the queue, and only image-less products need photos.
    data = tmp_path / "data.json"
    data.write_text(json.dumps({"products": [
        {"id": "7-11::新品", "image": None, "postUrls": ["u1"]},
        {"id": "7-11::已審", "image": None, "postUrls": ["u2"]},
        {"id": "7-11::有圖", "image": {"imageUrl": "x"}, "postUrls": ["u3"]},
    ]}), encoding="utf-8")
    manifest = tmp_path / "product_images.csv"
    with manifest.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([["product_id", "enabled"], ["7-11::已審", "0"]])

    todo = todo_products(data, manifest)
    rows = collect(todo, lambda url: [("https://p.example/1.jpg", "near")] if url == "u1" else [])
    assert [(r["product_id"], r["post_url"]) for r in rows] == [("7-11::新品", "u1")]


def test_product_whose_articles_have_no_link_still_reaches_the_reviewer():
    # Why: 2026-12-14, 131 image-less products had no review record at all; a
    # product with no link produced no candidate row, so nobody ever saw it.
    todo = [{"id": "7-11::無連結", "postUrls": ["u1", "u2"]}]
    rows = collect(todo, lambda url: [])
    assert rows == [{"product_id": "7-11::無連結", "post_url": "u1",
                     "image_url": "", "nearby_text": NO_LINKS}]


def test_unread_article_is_not_reported_as_having_no_link():
    # A failed fetch says nothing about the article, so no "no link" row.
    todo = [{"id": "7-11::讀不到", "postUrls": ["u1"]}]
    assert collect(todo, lambda url: None) == []
    todo = [{"id": "7-11::一篇讀不到", "postUrls": ["u1", "u2"]}]
    assert collect(todo, lambda url: None if url == "u1" else []) == []


def test_skipped_product_returns_only_with_a_newer_article_or_recheck(tmp_path):
    # Why: a recorded skip should not be reviewed again every day, but a new
    # article may bring a usable photo.
    data = tmp_path / "data.json"
    data.write_text(json.dumps({"products": [
        {"id": "7-11::舊略過", "image": None, "postUrls": ["u1"], "latestDate": "2026-12-01"},
        {"id": "7-11::新文章", "image": None, "postUrls": ["u2"], "latestDate": "2026-12-10"},
        {"id": "7-11::沒審過", "image": None, "postUrls": ["u3"], "latestDate": "2026-11-01"},
    ]}), encoding="utf-8")
    manifest = tmp_path / "product_images.csv"
    with manifest.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([["product_id", "enabled"]])
    skips = tmp_path / "image_review_skips.csv"
    with skips.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([
            ["product_id", "checked_at", "reason"],
            ["7-11::舊略過", "2026-12-05", "照片只拍到背面"],
            ["7-11::新文章", "2026-12-05", "文章裡沒有圖片連結"],
        ])

    assert [p["id"] for p in todo_products(data, manifest, skips)] == ["7-11::新文章", "7-11::沒審過"]
    assert len(todo_products(data, manifest, skips, recheck_skipped=True)) == 3
    assert len(todo_products(data, manifest, tmp_path / "missing.csv")) == 3


def test_committed_skip_file_has_the_expected_columns():
    from pathlib import Path

    from scripts.collect_image_candidates import DEFAULT_SKIPS, load_skips

    root = Path(__file__).resolve().parents[1]
    load_skips(root / DEFAULT_SKIPS)  # raises on wrong columns
