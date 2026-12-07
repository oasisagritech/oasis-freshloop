"""Render paper/manuscript.md to paper/FreshLoop-preprint.pdf with headless Edge or Chrome.

Usage: python paper/build_pdf.py   (needs `pip install markdown`)
"""
import pathlib
import shutil
import subprocess
import sys

import markdown

HERE = pathlib.Path(__file__).resolve().parent
CSS = """
@page { size: A4; margin: 20mm 18mm; }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.45; color: #111; }
h1 { font-size: 17pt; line-height: 1.25; margin: 0 0 8pt; }
h2 { font-size: 12.5pt; margin: 16pt 0 4pt; border-bottom: 1px solid #bbb; }
h3 { font-size: 11pt; margin: 12pt 0 3pt; }
table { border-collapse: collapse; margin: 6pt 0; font-size: 9pt; width: 100%; }
th, td { border: 1px solid #999; padding: 3pt 5pt; vertical-align: top; text-align: left; }
code { font-family: Consolas, monospace; font-size: 9pt; }
a { color: #1a4f8a; text-decoration: none; word-break: break-all; }
hr { border: 0; border-top: 1px solid #bbb; }
"""

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "msedge", "google-chrome", "chromium",
]


def main():
    text = (HERE / "manuscript.md").read_text(encoding="utf-8")
    if "{{RESULTS}}" in text:
        sys.exit("manuscript still has the {{RESULTS}} marker; run analysis.py --fill first")
    body = markdown.markdown(text, extensions=["tables"])
    html = HERE / "results" / "manuscript.html"
    html.write_text(f"<!doctype html><meta charset='utf-8'><title>FreshLoop preprint</title><style>{CSS}</style>{body}",
                    encoding="utf-8")
    exe = next((b for b in BROWSERS if pathlib.Path(b).exists() or shutil.which(b)), None)
    if not exe:
        sys.exit("no Edge or Chrome found")
    pdf = HERE / "FreshLoop-preprint.pdf"
    profile = HERE / "results" / ".browser-profile"
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profile}",
                    f"--print-to-pdf={pdf}", html.as_uri()], check=True, capture_output=True, timeout=120)
    shutil.rmtree(profile, ignore_errors=True)
    print(pdf, pdf.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
