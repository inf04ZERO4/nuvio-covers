"""Download the chosen Wikimedia Commons photos at full tile size."""
import json, time, urllib.request

PICKS = {"american": 0, "motor": 3, "baseball": 0, "rugby": 5, "hockey": 4, "tennis": 5}
UA = {"User-Agent": "nuvio-covers/1.0 (https://github.com/inf04ZERO4/nuvio-covers)"}
found = json.load(open("preview/candidates.json"))
for key, n in PICKS.items():
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(found[key][n]["url"], headers=UA), timeout=40) as r:
                open(f"preview/{key}.jpg", "wb").write(r.read())
            break
        except Exception as e:
            print("retry", key, e)
            time.sleep(10 * (i + 1))
