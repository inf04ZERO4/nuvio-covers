"""Download the chosen football photo at full tile size."""
import json, urllib.request

found = json.load(open("preview/candidates.json"))
UA = {"User-Agent": "nuvio-covers/1.0 (https://github.com/inf04ZERO4/nuvio-covers)"}
with urllib.request.urlopen(urllib.request.Request(found["football"][0]["url"], headers=UA), timeout=40) as r:
    open("preview/football.jpg", "wb").write(r.read())
