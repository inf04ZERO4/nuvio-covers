"""Rebuild folder covers from the current first title in each public catalog."""
import datetime, io, json, os, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageOps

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


# Bebas Neue, tall streaming-style capitals from Google Fonts
FONT_URL = "https://github.com/google/fonts/raw/main/ofl/bebasneue/BebasNeue-Regular.ttf"
_font = None


def title_font(size):
    global _font
    if _font is None:
        _font = fetch(FONT_URL)
    return ImageFont.truetype(io.BytesIO(_font), size)


def draw(image, label):
    im = ImageOps.fit(image.convert("RGB"), (1280, 720))
    shade = Image.new("L", (1, 720))
    for y in range(720):
        shade.putpixel((0, y), int(230 * max(0, (y - 320) / 400)))
    im.paste((0, 0, 0), (0, 0), shade.resize((1280, 720)))
    ImageDraw.Draw(im).text((60, 660), label.upper(), font=title_font(120), fill="white", anchor="ls")
    return im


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
