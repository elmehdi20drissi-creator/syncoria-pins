"""Rebuild assets/manifest.json from the files in assets/.

Kinds (from the file name prefix):
  screen-app-*   full screen of a web app demo (portrait 1000x1500)
  screen-page-*  one page of a PDF planner
  short          a screen-app-* listed in assets/skip.json: page too empty or badly cut, never use it for a pin
  listing-*      Etsy listing image
  pin-*          a pin made earlier
"""
import json, os
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
P = json.load(open(os.path.join(ROOT, "tools", "products.json")))
SKIP = json.load(open(os.path.join(A, "skip.json"))) if os.path.exists(os.path.join(A, "skip.json")) else {}
m = {}
for slug in sorted(os.listdir(A)):
    d = os.path.join(A, slug)
    if not os.path.isdir(d):
        continue
    items = []
    for f in sorted(os.listdir(d)):
        if not f.endswith(".jpg"):
            continue
        kind = "screen-app" if f.startswith("screen-app") else "screen-page" if f.startswith("screen-page") else f.split("-")[0]
        if f"{slug}/{f}" in SKIP:
            kind = "short"
        w, h = Image.open(os.path.join(d, f)).size
        items.append({"file": f"{slug}/{f}", "kind": kind, "w": w, "h": h})
    m[slug] = {"product": P.get(slug, {}).get("name", slug), "images": items}
json.dump(m, open(os.path.join(A, "manifest.json"), "w"), indent=1)
for k, v in m.items():
    c = {}
    for i in v["images"]:
        c[i["kind"]] = c.get(i["kind"], 0) + 1
    print(f"{k:30s}", c)
