"""Collect freely licensed sports photo candidates from Wikimedia Commons."""
import io, json, os, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageOps

SPORTS = {
    "football": "association football match players ball",
    "american": "american football game players tackle",
    "motor": "formula one racing car track",
    "baseball": "baseball batter swing game",
    "rugby": "rugby union match tackle",
    "basketball": "basketball game dunk players",
    "tennis": "tennis player serve match",
    "hockey": "ice hockey game players puck",
}
UA = {"User-Agent": "nuvio-covers/1.0 (https://github.com/inf04ZERO4/nuvio-covers)"}


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read()
        except Exception as e:
            print("retry", e)
            time.sleep(5 * (i + 1))
    raise RuntimeError("fetch failed")


sheet = Image.new("RGB", (6 * 320, len(SPORTS) * 180), (20, 20, 20))
found = {}
for row, (key, words) in enumerate(SPORTS.items()):
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 50,
        "gsrsearch": words + " filetype:bitmap filew:>1900",
        "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1280,
    })
    pages = json.loads(get("https://commons.wikimedia.org/w/api.php?" + q)).get("query", {}).get("pages", {})
    found[key] = []
    for p in sorted(pages.values(), key=lambda p: p["index"]):
        i = p["imageinfo"][0]
        lic = i["extmetadata"].get("LicenseShortName", {}).get("value", "")
        year = i["extmetadata"].get("DateTimeOriginal", {}).get("value", "")[:4]
        if not (lic.startswith(("CC0", "Public domain", "CC BY"))) or i["width"] < i["height"] * 1.35:
            continue
        if year.isdigit() and int(year) < 2008:
            continue
        try:
            im = Image.open(io.BytesIO(get(i["thumburl"]))).convert("RGB")
        except Exception as e:
            print("skip", e)
            continue
        n = len(found[key])
        cell = ImageOps.fit(im, (320, 180))
        ImageDraw.Draw(cell).text((6, 4), f"{key} {n}", fill=(255, 255, 0))
        sheet.paste(cell, (n * 320, row * 180))
        found[key].append({"title": p["title"], "url": i["thumburl"], "page": i["descriptionurl"], "license": lic,
                           "author": i["extmetadata"].get("Artist", {}).get("value", "")})
        time.sleep(1)
        if n == 5:
            break
os.makedirs("preview", exist_ok=True)
sheet.save("preview/candidates.jpg", quality=80)
json.dump(found, open("preview/candidates.json", "w"), indent=1)
