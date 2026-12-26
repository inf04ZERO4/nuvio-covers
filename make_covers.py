"""Rebuild folder covers from the current first title in each public catalog."""
import io, json, os, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageOps

BASE = "https://afternoon-heavy.pages.dev"
# file name: (label, type, catalog id)
COVERS = {
    "trending-movies": ("Trending Movies", "movie", "trending-movies-india"),
}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def draw(image, label):
    im = ImageOps.fit(image.convert("RGB"), (1280, 720))
    shade = Image.new("L", (1, 720))
    for y in range(720):
        shade.putpixel((0, y), int(230 * max(0, (y - 320) / 400)))
    im.paste((0, 0, 0), (0, 0), shade.resize((1280, 720)))
    ImageDraw.Draw(im).text((60, 600), label, font=ImageFont.truetype(FONT, 76), fill="white")
    return im


def main():
    os.makedirs("covers", exist_ok=True)
    for name, (label, kind, catalog) in COVERS.items():
        metas = json.loads(fetch(f"{BASE}/catalog/{kind}/{catalog}.json"))["metas"]
        for meta in metas[:5]:
            try:
                art = Image.open(io.BytesIO(fetch(meta["background"])))
                draw(art, label).save(f"covers/{name}.jpg", quality=88)
                print(name, "->", meta.get("name"))
                break
            except Exception as e:
                print("skip", meta.get("name"), e)
        else:
            raise SystemExit(f"no usable picture for {name}")


if __name__ == "__main__":
    main()
