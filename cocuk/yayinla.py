"""Meraklı Sorular kanalına yükler. cocuk/onay.txt satırı: "slug ozet YYYY-MM-DDTHH:MM:SSZ" (UTC).
Yalnızca izlenip onaylanmış sürüm, yalnızca bu kanala, çocuklara özel olarak planlanır."""
import json, os, pathlib, subprocess, sys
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
    duz = lambda a: json.dumps(a, ensure_ascii=False).lower().replace(" ", "").replace("ı", "i")
    hepsi = [a for a in z.istek("/accounts?platform=youtube")["data"] if a["platform"] == "youtube"]
    for a in hepsi: print("Bağlı:", {k: a.get(k) for k in ("username", "displayName", "name", "status", "isActive", "profileUrl") if k in a})
    kanal = [a for a in hepsi if "meraklisorular" in duz(a) and "stillunknown" not in duz(a)]
    if len(kanal) != 1:  # yanlış kanala asla yükleme
        raise SystemExit(f"Meraklı Sorular kanalı bulunamadı ya da birden fazla. Bağlı YouTube kanalları: {[a.get('username') or a.get('displayName') for a in hepsi]}")
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    for s in (KOK / "onay.txt").read_text(encoding="utf-8").splitlines():
        if not s.strip() or s[0] == "#": continue
        slug, ozet, slot = s.split()
        if slug in durum: continue
        ic = json.loads((KOK / f"icerik/{slug}.json").read_text(encoding="utf-8")); k = json.loads((KOK / f"kontrol/{slug}.json").read_text(encoding="utf-8"))
        assert k["ozet"] == ozet, f"{slug}: onaylanan sürüm değişmiş"
        p = z.istek("/posts", {"content": aciklama(ic, k["kunye"]), "tags": ic["etiketler"],
            "mediaItems": [{"type": "video", "url": f"https://cdn.jsdelivr.net/gh/{z.DEPO}@{sha}/cocuk/cikti/{k['video']}"}],
            "platforms": [{"platform": "youtube", "accountId": kanal[0]["id"], "platformOptions": {
                "title": ic["baslik"], "visibility": "public", "categoryId": "27", "madeForKids": True,
                "defaultLanguage": "tr", "defaultAudioLanguage": "tr", "containsSyntheticMedia": False}}],
            "scheduledFor": slot, "timezone": "UTC"}, **{"Idempotency-Key": f"cocuk-{slug}-{ozet}"})
        durum[slug] = {"durum": "planlandi", "slot": slot, "post_id": p.get("id") or p["post"]["id"]}
        DURUM.write_text(json.dumps(durum, ensure_ascii=False, indent=1), encoding="utf-8"); print("Planlandı:", slug, slot)


if __name__ == "__main__":
    main()
