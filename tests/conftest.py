"""Portfolio copy: skip the tests that check the private label caches and ops scripts.

The full project keeps its labelled data (data/labels/*.csv) and the scripts
that run the daily refresh on a home machine in a private repo. This copy ships
header-only label files and the bundled sample posts instead, so the tests that
assert on real committed rows or on those ops scripts cannot run here.
"""

import pytest

NEEDS_PRIVATE_DATA = (
    "tests/test_core.py::ExtractionRegressionTest::test_price_only_product_field_falls_back_to_title_name_and_primary_price",
    "tests/test_core.py::SentimentTest::test_override_ignores_trailing_punctuation",
    "tests/test_label_importers.py::test_required_label_failure_stops_before_later_layers",
    "tests/test_label_importers.py::test_rebackfill_",
    "tests/test_product_categories.py::test_the_committed_cache_is_found_from_any_working_directory",
    "tests/test_product_categories.py::test_every_committed_row_recomputes_its_own_fingerprint",
    "tests/test_product_images.py::test_manifest_keeps_encoding_and_leading_zero",
    "tests/test_vegetarian.py::test_every_vegetarian_label_reaches_a_published_product",
)


def pytest_collection_modifyitems(config, items):
    skip = pytest.mark.skip(reason="needs the private label data or ops scripts")
    for item in items:
        if item.nodeid.startswith(NEEDS_PRIVATE_DATA):
            item.add_marker(skip)
