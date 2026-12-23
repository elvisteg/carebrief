"""Tells Bing, Yandex and other IndexNow search engines about new pages right after a deploy.
Reads the list the build published (indexnow.json) from the live site. The key is public by design:
search engines check it against https://sanivius.com/c4329a11348a3d293f08e43fb17040aa.txt."""
import json
import sys
import urllib.request

KEY = "c4329a11348a3d293f08e43fb17040aa"
SITE = "https://sanivius.com/"


def main():
    try:
        with urllib.request.urlopen(SITE + "indexnow.json", timeout=30) as r:
            urls = json.load(r).get("urls") or []
    except Exception as exc:  # noqa: BLE001
        print(f"IndexNow: no list ({exc})"); return 0
    urls = [u for u in urls if u.startswith(SITE)][:10000]
    if not urls:
        print("IndexNow: nothing new"); return 0
    body = json.dumps({"host": "sanivius.com", "key": KEY, "keyLocation": SITE + KEY + ".txt", "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"IndexNow: sent {len(urls)} URLs, status {r.status}")
    except Exception as exc:  # noqa: BLE001
        print(f"IndexNow: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
