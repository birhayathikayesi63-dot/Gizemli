"""Meraklı Sorular kanalına yükler. cocuk/onay.txt satırı: "slug ozet YYYY-MM-DDTHH:MM:SSZ" (UTC).
Yalnızca izlenip onaylanmış sürüm, yalnızca bu kanala, çocuklara özel olarak planlanır."""
import datetime as dt, json, os, pathlib, subprocess, sys
KOK = pathlib.Path(__file__).parent; sys.path.insert(0, str(KOK.parent))
import yayinla as z

DURUM = KOK / "durum.json"


def aciklama(ic, kunye):
    k = {x["dosya"]: x for x in kunye + ic.get("ek_kunye", []) if x["lisans_ad"].upper().startswith("CC BY")}
    return "\n".join([ic["aciklama"], "", "Fotoğraflar (kırpıldı):", *[f"{x['yazar']}, {x['lisans_ad']}, {x['sayfa']}" for x in k.values()],
                      "", "Kaynaklar:", *ic["kaynaklar"], "", "#Shorts #meraklısorular #çocuklariçinbilim"])[:4900]


def main():
    assert z.ANAHTAR, "ZERNIO_API_KEY eksik"
    durum = json.loads(DURUM.read_text(encoding="utf-8")) if DURUM.exists() else {}
    yaz = lambda: DURUM.write_text(json.dumps(durum, ensure_ascii=False, indent=1), encoding="utf-8")
    hata = []
    for slug, d in durum.items():  # önceki yayınların sonucu
        if d["durum"] == "planlandi":
            p = z.istek(f"/posts/{d['post_id']}"); p = p.get("post", p); pl = (p.get("platforms") or [{}])[0]
            if p["status"] == "published": d.update(durum="yayinda", url=pl.get("platformPostUrl"))
            elif p["status"] in ("failed", "partial", "cancelled"):
                d.update(durum="hata", neden=str(pl.get("error") or p["status"])[:400]); hata.append(f"{slug}: {d['neden']}")
            print(slug, p["status"], d.get("url") or d.get("neden") or d["slot"])
    yaz()
    duz = lambda a: json.dumps(a, ensure_ascii=False).lower().replace(" ", "").replace("ı", "i")
    hepsi = [a for a in z.istek("/accounts?platform=youtube")["data"] if a["platform"] == "youtube"]
    for a in hepsi: print("Bağlı:", {k: a.get(k) for k in ("username", "displayName", "name", "status", "isActive", "profileUrl") if k in a})
    kanal = [a for a in hepsi if "meraklisorular" in duz(a) and "stillunknown" not in duz(a)]
    if len(kanal) != 1:  # yanlış kanala asla yükleme
        raise SystemExit(f"Meraklı Sorular kanalı bulunamadı ya da birden fazla. Bağlı YouTube kanalları: {[a.get('username') or a.get('displayName') for a in hepsi]}")
    sha = (subprocess.run(["git", "ls-remote", "origin", "refs/heads/cocuk-videolar"], capture_output=True, text=True, check=True).stdout.split() or [""])[0]
    dolu = {d["slot"] for d in durum.values()}
    for s in (KOK / "onay.txt").read_text(encoding="utf-8").splitlines():
        if not s.strip() or s[0] == "#": continue
        slug, ozet, slot = s.split()
        if slug in durum: continue
        ic = json.loads((KOK / f"icerik/{slug}.json").read_text(encoding="utf-8")); k = json.loads((KOK / f"kontrol/{slug}.json").read_text(encoding="utf-8"))
        assert k["ozet"] == ozet, f"{slug}: onaylanan sürüm değişmiş"
        kalan = (dt.datetime.fromisoformat(slot.replace("Z", "+00:00")) - dt.datetime.now(dt.timezone.utc)).total_seconds()
        assert kalan > 600 and slot not in dolu, f"{slug}: yayın saati geçmiş veya dolu: {slot}"
        dolu.add(slot)
        p = z.istek("/posts", {"content": aciklama(ic, k["kunye"]), "tags": ic["etiketler"],
            "mediaItems": [{"type": "video", "url": f"https://cdn.jsdelivr.net/gh/{z.DEPO}@{sha}/{k['video']}"}],
            "platforms": [{"platform": "youtube", "accountId": kanal[0]["id"], "platformOptions": {
                "title": ic["baslik"], "visibility": "public", "categoryId": "27", "madeForKids": True,
                "defaultLanguage": "tr", "defaultAudioLanguage": "tr", "containsSyntheticMedia": False}}],
            "scheduledFor": slot, "timezone": "UTC"}, **{"Idempotency-Key": f"cocuk-{slug}-{ozet}"})
        durum[slug] = {"durum": "planlandi", "slot": slot, "post_id": p.get("id") or p["post"]["id"]}
        yaz(); print("Planlandı:", slug, slot)

    if hata: raise SystemExit("Yayın hatası:\n" + "\n".join(hata))


if __name__ == "__main__":
    main()
