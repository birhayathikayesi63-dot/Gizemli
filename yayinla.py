"""Onaylı videoları sabit saatlere planlar (Zernio) ve öncekilerin sonucunu denetler.
Yalnızca onay.txt içinde "slug ozet" satırı olan, yani izlenip onaylanmış sürüm yayınlanır.
DUR adlı dosya varsa hiçbir şey yayınlanmaz."""
import datetime as dt, json, os, pathlib, subprocess, urllib.error, urllib.request

API = "https://api.zernio.com/v2"
SAATLER = os.environ.get("SAATLER") or "15:00,19:00,23:00"  # UTC; Türkiye 18:00, 22:00, 02:00
KAYDIR = {"2027-01-10T15:00:00Z": "2027-01-10T13:00:00Z"}  # uzun video günü: aynı saatte çıkacak Short öne alınır
ANAHTAR = os.environ.get("ZERNIO_API_KEY", "").strip()
DEPO = os.environ.get("GITHUB_REPOSITORY", "")
DURUM = pathlib.Path("durum.json")


def istek(yol, govde=None, **baslik):
    r = urllib.request.Request(API + yol, json.dumps(govde).encode() if govde else None,
                               {"Authorization": f"Bearer {ANAHTAR}", "Content-Type": "application/json",
                                "User-Agent": "StillUnknownBot/1.0", **baslik})
    try:
        with urllib.request.urlopen(r, timeout=90) as c:
            return json.load(c)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Zernio {e.code}: {e.read().decode(errors='replace')[:600]}")


def video_adresi(ad):
    sha = subprocess.run(["git", "ls-remote", "origin", "refs/heads/videolar"], capture_output=True, text=True, check=True).stdout.split()[0]
    for u in (f"https://cdn.jsdelivr.net/gh/{DEPO}@{sha}/{ad}", f"https://raw.githubusercontent.com/{DEPO}/videolar/{ad}"):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, method="HEAD", headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as c:
                print("video adresi", c.status, c.headers.get("Content-Type"), u)
                return u
        except OSError as e:
            print("adres olmadı", u, e)
    raise RuntimeError(f"video adresine ulaşılamadı: {ad}")


def aciklama(ic, kunye):
    s = [ic["aciklama"], "", "Sources:", *ic["kaynaklar"]]
    k = {x["dosya"]: x for x in kunye if x["lisans_ad"].upper().startswith("CC BY")}
    if k:
        s += ["", "Photos:"] + [f"{x['yazar']}, {x['lisans_ad']}, {x['sayfa']} (cropped)" for x in k.values()]
    s += ["", "#Shorts #mystery #history"]
    return "\n".join(s)[:4900]


def planla(slug, k, slot, hesap):
    ic = json.loads(pathlib.Path(f"icerik/{slug}.json").read_text(encoding="utf-8"))
    p = istek("/posts", {
        "content": aciklama(ic, k["kunye"]), "tags": ic["etiketler"],
        "mediaItems": [{"type": "video", "url": video_adresi(k["video"])}],
        "platforms": [{"platform": "youtube", "accountId": hesap, "platformOptions": {
            "title": ic["baslik"], "visibility": "public", "categoryId": "27", "madeForKids": False,
            "defaultLanguage": "en", "defaultAudioLanguage": "en",
            "containsSyntheticMedia": bool(ic.get("yapay_gorsel"))}}],
        "scheduledFor": slot, "timezone": "UTC"}, **{"Idempotency-Key": f"{slug}-{k['ozet']}"})
    return p.get("id") or p["post"]["id"]


def main():
    if pathlib.Path("DUR").exists():
        return print("::notice::DUR dosyası var, yayın kapalı.")
    if not ANAHTAR:
        for f in sorted(pathlib.Path("kontrol").glob("*.json")):  # bağlantı denemesi
            video_adresi(json.loads(f.read_text(encoding="utf-8"))["video"])
        return print("::notice::ZERNIO_API_KEY henüz eklenmemiş, yayın yapılmadı.")
    durum = json.loads(DURUM.read_text(encoding="utf-8")) if DURUM.exists() else {}
    yaz = lambda: DURUM.write_text(json.dumps(durum, ensure_ascii=False, indent=1), encoding="utf-8")
    hata = []
    for slug, d in durum.items():  # önceki yayınların sonucu
        if d.get("durum") == "planlandi" and d.get("post_id"):
            try:
                p = istek(f"/posts/{d['post_id']}")
                p = p.get("post", p)
                pl = (p.get("platforms") or [{}])[0]
                if p["status"] == "published":
                    d.update(durum="yayinda", url=pl.get("platformPostUrl"))
                elif p["status"] in ("failed", "partial", "cancelled"):
                    d.update(durum="hata", neden=str(pl.get("error") or p["status"])[:400])
                    hata.append(f"{slug}: {d['neden']}")
            except RuntimeError as e:
                hata.append(f"{slug}: {e}")
    yaz()
    kanallar = [a for a in istek("/accounts?platform=youtube")["data"] if a["platform"] == "youtube"
                and "stillunknown" in json.dumps(a).lower().replace(" ", "")]
    if len(kanallar) != 1:  # yanlış kanala asla yükleme (başka kanallar da bağlı olabilir)
        raise SystemExit(f"Zernio'da tam bir Still Unknown kanalı bağlı olmalı, bulunan: {len(kanallar)}")
    onay = {tuple(s.split()[:2]) for s in pathlib.Path("onay.txt").read_text().splitlines() if s.strip() and s[0] != "#"}
    hazir = []
    for f in sorted(pathlib.Path("kontrol").glob("*.json")):
        k = json.loads(f.read_text(encoding="utf-8"))
        if (f.stem, k["ozet"]) in onay and f.stem not in durum:
            hazir.append((f.stem, k))
    simdi = dt.datetime.now(dt.timezone.utc)
    dolu = {d.get("slot") for d in durum.values()}
    slotlar = []
    for gun in (0, 1):
        for s in SAATLER.split(","):
            h, m = map(int, s.strip().split(":"))
            z = (simdi + dt.timedelta(days=gun)).replace(hour=h, minute=m, second=0, microsecond=0)
            if dt.timedelta(minutes=10) < z - simdi <= dt.timedelta(hours=24):
                y = z.strftime("%Y-%m-%dT%H:%M:%SZ")
                y = KAYDIR.get(y, y)
                if y > (simdi + dt.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ"):
                    slotlar.append(y)
    for slot in [s for s in slotlar if s not in dolu]:
        if not hazir:
            print("::warning::Onaylı hazır video kalmadı.")
            break
        slug, k = hazir.pop(0)
        try:
            durum[slug] = {"durum": "planlandi", "slot": slot, "post_id": planla(slug, k, slot, kanallar[0]["id"])}
            print("Planlandı:", slug, slot)
        except RuntimeError as e:  # aynı anahtarla sonraki çalışmada tekrar denenir
            hata.append(f"{slug}: {e}")
        yaz()
    if hata:
        raise SystemExit("Yayın hatası:\n" + "\n".join(hata))


if __name__ == "__main__":
    main()
