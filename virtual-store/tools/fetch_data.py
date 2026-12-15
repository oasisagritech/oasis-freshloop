"""Refresh the raw data snapshots in virtual-store/data/raw (needs network).

    python virtual-store/tools/fetch_data.py

WFP Egypt food prices (HDX, CC BY-IGO) and FAOSTAT consumer price indices for
Egypt (CC BY 4.0). Rerun run_all.py afterwards; note the access date in
data/SOURCES.md.
"""
import csv
import io
import os
import urllib.request
import zipfile

RAW = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")
WFP = ("https://data.humdata.org/dataset/230e991f-3438-4763-8044-e424b5a67bec/resource/"
       "561cea27-29af-40b8-bf3f-633c734cecb2/download/wfp_food_prices_egy.csv")
WFP_MARKETS = ("https://data.humdata.org/dataset/230e991f-3438-4763-8044-e424b5a67bec/resource/"
               "e20b5388-eced-4999-875c-a30886fa8428/download/wfp_markets_egy.csv")
FAO = ("https://bulks-faostat.fao.org/production/"
       "ConsumerPriceIndices_E_All_Data_(Normalized).zip")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "oasis-freshloop-virtual-store"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main():
    os.makedirs(RAW, exist_ok=True)
    for url, name in ((WFP, "wfp_food_prices_egy.csv"), (WFP_MARKETS, "wfp_markets_egy.csv")):
        with open(os.path.join(RAW, name), "wb") as f:
            f.write(get(url))
        print("wrote", name)
    z = zipfile.ZipFile(io.BytesIO(get(FAO)))
    name = [n for n in z.namelist() if "All_Data" in n][0]
    rows = csv.DictReader(io.TextIOWrapper(z.open(name), encoding="latin-1"))
    with open(os.path.join(RAW, "faostat_cpi_egypt.csv"), "w", newline="", encoding="utf-8") as f:
        w = None
        for r in rows:
            if r["Area"] != "Egypt":
                continue
            if w is None:
                w = csv.DictWriter(f, fieldnames=list(r.keys()))
                w.writeheader()
            w.writerow(r)
    print("wrote faostat_cpi_egypt.csv")


if __name__ == "__main__":
    main()
