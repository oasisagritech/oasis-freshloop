"""Copy the results page into a local oasisagritech-site checkout (no deploy).

    python virtual-store/build_site_page.py [path/to/oasisagritech-site/public]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from vstore.report import build_site  # noqa: E402

site = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.dirname(HERE)), "oasisagritech-site", "public")
with open(os.path.join(HERE, "results", "summary.json"), encoding="utf-8") as f:
    summary = json.load(f)
print(build_site(summary, site))
