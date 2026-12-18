from scripts.fetch_family_images import wanted_cmnos


def test_only_imageless_unreviewed_familymart_products_with_a_cmno():
    # Why: the daily run must not re-fetch photos for products that already
    # have one or were already decided (incl. removals), nor touch other brands.
    products = [
        {"id": "全家::要", "brand": "全家", "productName": "要", "image": None},
        {"id": "全家::有圖", "brand": "全家", "productName": "有圖", "image": {"imageUrl": "x"}},
        {"id": "全家::已審", "brand": "全家", "productName": "已審", "image": None},
        {"id": "全家::沒編號", "brand": "全家", "productName": "沒編號", "image": None},
        {"id": "7-11::要", "brand": "7-11", "productName": "要", "image": None},
    ]
    cmno = {"官方要": "001", "官方有圖": "002", "官方已審": "003"}

    def official_name_for(brand, name):
        return "官方" + name

    got = wanted_cmnos(products, {"全家::已審"}, official_name_for, cmno)
    assert got == {"全家::要": "001"}


def test_skipped_familymart_product_waits_for_a_newer_article():
    # Why: Codex on #155. A skip recorded in image_review_skips.csv must keep
    # the official photo out of the daily queue too, or it is re-reviewed daily.
    products = [
        {"id": "全家::略過", "brand": "全家", "productName": "略過", "image": None, "latestDate": "2026-12-01"},
        {"id": "全家::新文", "brand": "全家", "productName": "新文", "image": None, "latestDate": "2026-12-10"},
    ]
    cmno = {"官方略過": "001", "官方新文": "002"}
    skipped = {"全家::略過": "2026-12-05", "全家::新文": "2026-12-05"}

    def official_name_for(brand, name):
        return "官方" + name

    assert wanted_cmnos(products, set(), official_name_for, cmno, skipped) == {"全家::新文": "002"}
    assert len(wanted_cmnos(products, set(), official_name_for, cmno)) == 2
