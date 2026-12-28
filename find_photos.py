"""Collect freely licensed photo candidates for the remaining sports tiles."""
import io, json, os, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageOps

SPORTS = {
    "football": "footballer shooting ball stadium match",
    "basketball": "basketball dunk",
    "cricket": "cricket batsman shot",
    "fight": "boxing match ring punch",
    "golf": "golfer swing tee",
    "darts": "darts dartboard",
    "other": "athletics sprint race stadium",
    "livenow": "stadium floodlights night crowd",
    "channels": "television camera operator stadium",
    "today": "stadium sunset pitch",
}
UA = {"User-Agent": "nuvio-covers/1.0 (https://github.com/inf04ZERO4/nuvio-covers)"}


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read()
        except Exception as e:
            print("retry", e)
            time.sleep(8 * (i + 1))
    raise RuntimeError("fetch failed")


os.makedirs("preview/more", exist_ok=True)
found = {}
sheet = Image.new("RGB", (8 * 320, len(SPORTS) * 180), (20, 20, 20))
for row, (key, words) in enumerate(SPORTS.items()):
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 50,
        "gsrsearch": words + " filetype:bitmap filew:>1600",
        "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1280,
    })
    for attempt in range(8):
        res = json.loads(get("https://commons.wikimedia.org/w/api.php?" + q))
        if "error" not in res:
            break
        time.sleep(15 * (attempt + 1))
    pages = res.get("query", {}).get("pages", {})
    print(key, "results", len(pages))
    found[key] = []
    for p in sorted(pages.values(), key=lambda p: p["index"]):
        i = p["imageinfo"][0]
        meta = i["extmetadata"]
        lic = meta.get("LicenseShortName", {}).get("value", "")
        year = meta.get("DateTimeOriginal", {}).get("value", "")[:4]
        if not lic.startswith(("CC0", "Public domain", "CC BY")) or i["width"] < i["height"] * 1.3:
            continue
        if year.isdigit() and int(year) < 2008:
            continue
        try:
            data = get(i["thumburl"])
            im = Image.open(io.BytesIO(data)).convert("RGB")
        except Exception as e:
            print("skip", e)
            continue
        n = len(found[key])
        open(f"preview/more/{key}-{n}.jpg", "wb").write(data)
        cell = ImageOps.fit(im, (320, 180))
        ImageDraw.Draw(cell).text((6, 4), f"{key} {n}", fill=(255, 255, 0))
        sheet.paste(cell, (n * 320, row * 180))
        found[key].append({"title": p["title"], "page": i["descriptionurl"], "license": lic,
                           "author": meta.get("Artist", {}).get("value", "")})
        time.sleep(2)
        if n == 7:
            break
    sheet.save("preview/more.jpg", quality=80)
    json.dump(found, open("preview/more.json", "w"), indent=1)
