"""Rebuild folder covers from the current first title in each public catalog."""
import datetime, io, json, os, urllib.parse, urllib.request
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

HEAVY = "https://afternoon-heavy.pages.dev"
ACCESS = "https://varad25.github.io/bollywood-ott"
# file name, label, add-on, type, catalog id
COVERS = [
    ("trending-movies", "Trending Movies", HEAVY, "movie", "trending-movies-india"),
    ("trending-shows", "Trending Shows", HEAVY, "series", "trending-series-india"),
    ("top-10-movies", "Top 10 Movies", HEAVY, "movie", "top10_india"),
    ("top-10-shows", "Top 10 Shows", HEAVY, "series", "top10_india_series"),
    ("new-on-ott", "New on OTT", ACCESS, "movie", "ab-new-movie"),
    ("new-movies", "New Movies", HEAVY, "movie", "recent-indian-movies"),
    ("new-shows", "New Shows", HEAVY, "series", "recent-indian-webseries"),
    ("top-rated-movies", "Top Rated Movies", HEAVY, "movie", "top-rated-indian-movies"),
    ("top-rated-shows", "Top Rated Shows", HEAVY, "series", "top-rated-indian-webseries"),
    ("feel-good-shows", "Feel Good Shows", HEAVY, "series", "feel_good_indian_series"),
    ("hot-worldwide", "Hot Worldwide", HEAVY, "movie", "hot-worldwide"),
    ("sci-fi", "Sci-Fi", HEAVY, "movie", "top-scifi-movies"),
]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


# Neon titles: Montserrat from Google Fonts, glowing two-colour letters
FONT_URL = "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf"
_font = None
W, H = 1280, 720

# label: (small line, left colour, right colour, small line colour)
STYLE = {
    "Trending Movies": ("WHAT INDIA IS WATCHING NOW", (255, 45, 45), (255, 170, 40), (255, 130, 70)),
    "Trending Shows": ("THE SERIES MAKING NOISE", (40, 210, 255), (130, 110, 255), (90, 200, 255)),
    "Top 10 Movies": ("INDIA'S MOST WATCHED FILMS", (255, 30, 40), (40, 140, 255), (255, 70, 130)),
    "Top 10 Shows": ("THE SERIES EVERYONE IS ON", (30, 230, 170), (190, 255, 90), (90, 235, 160)),
    "New on OTT": ("JUST LANDED ON STREAMING", (255, 140, 0), (255, 40, 110), (255, 180, 60)),
    "New Movies": ("FRESH RELEASES", (255, 40, 140), (150, 80, 255), (255, 110, 180)),
    "New Shows": ("FRESH SEASONS & PREMIERES", (0, 220, 200), (60, 140, 255), (70, 225, 210)),
    "Top Rated Movies": ("THE BEST REVIEWED FILMS", (255, 190, 30), (255, 90, 30), (255, 200, 80)),
    "Top Rated Shows": ("THE BEST REVIEWED SERIES", (255, 215, 60), (80, 220, 140), (240, 215, 90)),
    "Feel Good Shows": ("LIGHT AND EASY WATCHING", (255, 110, 160), (255, 190, 60), (255, 160, 130)),
    "Hot Worldwide": ("BIG HITS FROM EVERYWHERE", (255, 60, 30), (255, 40, 170), (255, 100, 100)),
    "Sci-Fi": ("FUTURE, SPACE AND BEYOND", (50, 240, 255), (180, 70, 255), (100, 225, 255)),
    "Popular Right Now": ("KOREAN HITS", (255, 50, 100), (80, 120, 255), (255, 100, 150)),
    "Recent Releases": ("LATEST FROM KOREA", (40, 230, 200), (90, 130, 255), (80, 220, 220)),
    "Top Rated All-Time": ("KOREAN CLASSICS AND FAVOURITES", (255, 200, 50), (255, 70, 90), (255, 190, 90)),
}


def fetch_font():
    global _font
    if _font is None:
        _font = fetch(FONT_URL)
    return _font


def title_font(size, weight):
    f = ImageFont.truetype(io.BytesIO(fetch_font()), size)
    f.set_variation_by_axes([weight])
    return f


def draw(image, label):
    sub, left, right, small = STYLE[label]
    art = ImageOps.fit(image.convert("RGB"), (W, H))
    bg = ImageEnhance.Brightness(art).enhance(0.45)
    text, size = label.upper(), 170
    while title_font(size, 900).getlength(text) > W - 100:
        size -= 4
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text((W / 2, 375), text, font=title_font(size, 900), fill=255, anchor="ms")
    ramp = Image.linear_gradient("L").rotate(90).resize((W, H))
    grad = Image.composite(Image.new("RGB", (W, H), right), Image.new("RGB", (W, H), left), ramp)
    texture = ImageEnhance.Brightness(ImageEnhance.Contrast(art).enhance(1.3)).enhance(1.7)
    fill = Image.blend(grad, ImageChops.screen(texture, grad), 0.45)
    for radius, strength in ((28, 0.9), (9, 0.7)):
        glow = mask.filter(ImageFilter.GaussianBlur(radius))
        bg.paste(grad, (0, 0), glow.point(lambda v: int(min(255, v * 1.6) * strength)))
    bg.paste((255, 245, 235), (0, 0), mask.filter(ImageFilter.MaxFilter(5)))
    bg.paste(fill, (0, 0), mask.filter(ImageFilter.MinFilter(3)))
    pen, small_font, track = ImageDraw.Draw(bg), title_font(34, 700), 5
    x = (W - (sum(small_font.getlength(c) + track for c in sub) - track)) / 2
    for c in sub:
        pen.text((x, 455), c, font=small_font, fill=small, anchor="ls")
        x += small_font.getlength(c) + track
    return bg


# file name, label, sort order, minimum votes (same filters as the Nuvio folders)
KOREAN = [
    ("korean-popular", "Popular Right Now", "popularity.desc", 30),
    ("korean-recent", "Recent Releases", "first_air_date.desc", 5),
    ("korean-top-rated", "Top Rated All-Time", "vote_average.desc", 30),
]


def korean(used):
    key = os.environ.get("TMDB_API_KEY", "").strip()
    if not key:
        print("no TMDB key, skipping Korean covers")
        return
    for name, label, sort, votes in KOREAN:
        query = urllib.parse.urlencode({
            "api_key": key, "with_origin_country": "KR", "sort_by": sort,
            "vote_count.gte": votes, "include_adult": "false",
            "first_air_date.lte": datetime.date.today().isoformat(),
        })
        shows = json.loads(fetch(f"https://api.themoviedb.org/3/discover/tv?{query}"))["results"]
        pics = [(x["name"], "https://image.tmdb.org/t/p/w1280" + x["backdrop_path"])
                for x in shows if x.get("backdrop_path")]
        for title, url in sorted(pics, key=lambda p: p[1] in used):
            draw(Image.open(io.BytesIO(fetch(url))), label).save(f"covers/{name}.jpg", quality=88)
            used.add(url)
            print(name, "->", title)
            break


def main():
    os.makedirs("covers", exist_ok=True)
    used, failed = set(), []
    for name, label, base, kind, catalog in COVERS:
        try:
            metas = json.loads(fetch(f"{base}/catalog/{kind}/{catalog}.json"))["metas"]
        except Exception as e:
            print("catalog failed", name, e)
            failed.append(name)
            continue
        # prefer a picture no other folder is already using
        picks = sorted(metas[:15], key=lambda m: m.get("background") in used)
        for meta in picks:
            try:
                art = Image.open(io.BytesIO(fetch(meta["background"])))
                draw(art, label).save(f"covers/{name}.jpg", quality=88)
                used.add(meta["background"])
                print(name, "->", meta.get("name"))
                break
            except Exception as e:
                print("skip", meta.get("name"), e)
        else:
            failed.append(name)
    if len(failed) == len(COVERS):
        raise SystemExit("no covers could be made")
    korean(used)


if __name__ == "__main__":
    main()
