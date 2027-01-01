"""uzun-onay.txt içindeki "slug çalışma_no 2027-01-02T17:00:00Z" satırlarını Zernio'ya planlar. Aynı slug iki kez planlanmaz (uzun-durum.json)."""
import json, pathlib, subprocess, urllib.request
import yayinla as y

DURUM = pathlib.Path("uzun-durum.json")


def yukle(yol, tur):
    """Dosyayı Zernio deposuna koyar, herkese açık adresini döndürür."""
    r = urllib.request.Request("https://zernio.com/api/v1/media/presign", json.dumps({"filename": yol.name, "contentType": tur, "size": yol.stat().st_size}).encode(),
                               {"Authorization": f"Bearer {y.ANAHTAR}", "Content-Type": "application/json", "User-Agent": "StillUnknownBot/1.0"})
    with urllib.request.urlopen(r, timeout=90) as c:
        d = json.load(c)
    subprocess.run(["curl", "-fsS", "--retry", "3", "-X", "PUT", "-H", f"Content-Type: {tur}", "-T", str(yol), d["uploadUrl"]], check=True)
    print("yüklendi:", yol.name, yol.stat().st_size)
    return d["publicUrl"]


def metin(ic, rap):
    s = [ic["aciklama"], "", "CHAPTERS", *rap["bolumler"], "", "SOURCES", *ic["kaynaklar"], "", "3D models: original illustrations.", "", "PHOTOS (Wikimedia Commons, cropped)"]
    kisa = [k.rsplit(" ", 1)[0] for k in rap["krediler"] if "CC BY" in k]
    t = "\n".join(s)
    for k in kisa:
        if len((t + "\n" + k).encode()) > 4850:
            raise SystemExit("Fotoğraf künyeleri açıklamaya sığmıyor")
        t += "\n" + k
    return t.replace("<", "").replace(">", "")


def main():
    durum = json.loads(DURUM.read_text()) if DURUM.exists() else {}
    for slug, d in durum.items():
        if d["durum"] == "planlandi":
            p = y.istek(f"/posts/{d['post_id']}"); p = p.get("data", p)
            print("DURUM", slug, json.dumps(p, ensure_ascii=False)[:1500])
    ks = [a for a in y.istek("/accounts?platform=youtube")["data"] if a["platform"] == "youtube" and "stillunknown" in json.dumps(a).lower().replace(" ", "")]
    if len(ks) != 1:
        raise SystemExit(f"Tam bir Still Unknown kanalı olmalı, bulunan: {len(ks)}")
    for sat in pathlib.Path("uzun-onay.txt").read_text().splitlines():
        if not sat.strip() or sat[0] == "#":
            continue
        slug, no, slot = sat.split()
        if slug in durum:
            continue
        for ad in ("video", "kontrol"):
            subprocess.run(["gh", "run", "download", no, "-n", ad, "-D", f"indir/{ad}"], check=True)
        v = pathlib.Path(f"indir/video/{slug}.mp4")
        ic = json.loads(pathlib.Path(f"uzun/{slug}.json").read_text(encoding="utf-8"))
        rap = json.loads(pathlib.Path("indir/kontrol/rapor.json").read_text(encoding="utf-8"))
        medya = {"type": "video", "url": yukle(v, "video/mp4")}
        kapak = pathlib.Path(f"uzun/{slug}.jpg")
        if kapak.exists():
            medya["thumbnail"] = yukle(kapak, "image/jpeg")
        p = y.istek("/posts", {"content": metin(ic, rap), "tags": ic["etiketler"], "mediaItems": [medya],
            "platforms": [{"platform": "youtube", "accountId": ks[0]["id"], "platformOptions": {
                "title": ic["baslik"], "visibility": "public", "categoryId": "27", "madeForKids": False,
                "defaultLanguage": "en", "defaultAudioLanguage": "en", "containsSyntheticMedia": False}}],
            "scheduledFor": slot, "timezone": "UTC"}, **{"Idempotency-Key": f"{slug}-{no}"})
        durum[slug] = {"durum": "planlandi", "slot": slot, "post_id": p.get("id")}
        DURUM.write_text(json.dumps(durum, indent=1))
        print("Planlandı:", slug, slot, json.dumps(p, ensure_ascii=False)[:1200])


if __name__ == "__main__":
    main()
