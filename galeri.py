"""galeri.txt satırlarındaki Commons kategorisi ("kategori:Category:X") veya dosya adı başlangıcı ("ilk:X") için
serbest lisanslı fotoğrafların küçük resimlerini fotograf/galeri-N.jpg ve listesini galeri.json yapar (arama sınırına takılmaz)."""
import json, re
from PIL import Image, ImageDraw
from uret import KOK, commons, lisans_uygun, resim_indir

kayit = {}
for n, s in enumerate(filter(None, map(str.strip, (KOK / "galeri.txt").read_text(encoding="utf-8").splitlines())), 1):
    tur, deg = s.split(":", 1)
    p = dict(generator="allimages", gaiprefix=deg, gailimit=50) if tur == "ilk" else dict(generator="categorymembers", gcmtitle=deg, gcmtype="file", gcmlimit=50)
    try:
        l = [a for a in commons(**p) if lisans_uygun(a["lisans"]) and a["mime"].startswith("image/") and "svg" not in a["mime"] and min(a["w"], a["h"]) >= 500]
    except Exception as e:
        print(s, "olmadı:", e); continue
    print(s, len(l))
    kayit[f"{n} {s}"] = [a["dosya"] for a in l]
    im = Image.new("RGB", (10 * 190, (len(l) + 9) // 10 * 210 or 10), (20, 20, 20)); d = ImageDraw.Draw(im)
    for i, a in enumerate(l):
        x, y = i % 10 * 190, i // 10 * 210
        try:
            k = resim_indir({**a, "url": re.sub(r"/\d+px-", "/250px-", a["url"])}); k.thumbnail((186, 190)); im.paste(k, (x, y + 14))
        except Exception as e:
            print(a["dosya"], e)
        d.text((x + 2, y + 1), f"{i} {a['dosya'][5:32]}".encode("ascii", "replace").decode(), fill=(255, 255, 0))
    im.save(KOK / "fotograf" / f"galeri-{n}.jpg", quality=80)
(KOK / "fotograf" / "galeri.json").write_text(json.dumps(kayit, ensure_ascii=False, indent=1), encoding="utf-8")
