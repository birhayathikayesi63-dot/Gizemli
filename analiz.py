"""Son 7 günde en çok izlenen kısa videoları bulup rapor yazar."""
import datetime as dt, json, os, time, urllib.parse, urllib.request

KEY = os.environ["YOUTUBE_API_KEY"]
KONULAR = ["ancient mystery", "science facts", "history mystery",
           "archaeology discovery", "future technology"]

def api(yol, **p):
    url = f"https://www.googleapis.com/youtube/v3/{yol}?" + urllib.parse.urlencode({**p, "key": KEY})
    for deneme in range(3):  # geçici hatada tekrar dener
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except OSError:
            if deneme == 2:
                raise
            time.sleep(5 * (deneme + 1))

once = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
satirlar = ["# Günlük trend raporu"]
for konu in KONULAR:
    bulunan = api("search", part="id", q=konu, type="video", order="viewCount",
                  videoDuration="short", publishedAfter=once,
                  relevanceLanguage="en", maxResults=10)
    ids = ",".join(x["id"]["videoId"] for x in bulunan.get("items", []))
    satirlar.append(f"\n## {konu}")
    if not ids:
        satirlar.append("Sonuç yok.")
        continue
    videolar = api("videos", part="snippet,statistics", id=ids)["items"]
    videolar.sort(key=lambda v: int(v["statistics"].get("viewCount", 0)), reverse=True)
    for v in videolar[:5]:
        izlenme = int(v["statistics"].get("viewCount", 0))
        satirlar.append(f"- {izlenme:,} izlenme: [{v['snippet']['title']}](https://youtu.be/{v['id']})")

rapor = "\n".join(satirlar)
print(rapor)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
        f.write(rapor)
