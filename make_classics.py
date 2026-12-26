"""One-off: collage covers for the two classic cartoon folders."""
import io, json, os, urllib.parse
from PIL import Image, ImageDraw, ImageFont, ImageOps
from make_covers import fetch, FONT

SETS = {
    "classics-greats": ("All-Time Greats", ["ThunderCats 1985", "SilverHawks 1986", "He-Man and the Masters of the Universe 1983"]),
    "classics-saturday": ("Saturday Morning & Classics", ["Scooby-Doo, Where Are You! 1969", "The Flintstones 1960", "Tom and Jerry 1965"]),
}


def backdrop(entry):
    title, year = entry.rsplit(" ", 1)
    key = os.environ["TMDB_API_KEY"].strip()
    q = urllib.parse.urlencode({"api_key": key, "query": title})
    found = [x for x in json.loads(fetch(f"https://api.themoviedb.org/3/search/tv?{q}"))["results"] if x.get("backdrop_path")]
    best = next((x for x in found if (x.get("first_air_date") or "").startswith(year)), found[0])
    print(entry, "->", best["name"], best.get("first_air_date"))
    return Image.open(io.BytesIO(fetch("https://image.tmdb.org/t/p/w1280" + best["backdrop_path"]))).convert("RGB")


os.makedirs("static", exist_ok=True)
for name, (label, shows) in SETS.items():
    canvas = Image.new("RGB", (1280, 720))
    for i, show in enumerate(shows):
        x0, x1 = i * 1280 // 3, (i + 1) * 1280 // 3
        canvas.paste(ImageOps.fit(backdrop(show), (x1 - x0, 720)), (x0, 0))
    shade = Image.new("L", (1, 720))
    for y in range(720):
        shade.putpixel((0, y), int(240 * max(0, min(1, (y - 380) / 260))))
    canvas.paste((0, 0, 0), (0, 0), shade.resize((1280, 720)))
    d = ImageDraw.Draw(canvas)
    d.text((640, 640), label, font=ImageFont.truetype(FONT, 68), fill="#ffd21f", anchor="mm", stroke_width=3, stroke_fill="black")
    canvas.save(f"static/{name}.jpg", quality=90)
