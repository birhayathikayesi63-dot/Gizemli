"""icerik/*.json -> bitmiş dikey video (ses, gerçek fotoğraf, altyazı, müzik, kontrol).
Kullanım: python uret.py [slug ...]   SAHTE=1: internet ve ses modeli olmadan deneme."""
import hashlib, html, io, json, math, os, pathlib, re, subprocess, sys, time, urllib.parse, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H, FPS, HZ = 1080, 1920, 30, 24000
SAHTE = os.environ.get("SAHTE") == "1"
KOK = pathlib.Path(__file__).parent
CIKTI = KOK / "cikti"
UA = "StillUnknownBot/1.0 (https://github.com/birhayathikayesi63-dot/gizemli)"
KAPANIS = 1.4  # kapanış yazısının süresi (sn)
SARI, BEYAZ = (255, 209, 64), (255, 255, 255)
_k = None


def ozet_al(yol):
    return hashlib.sha256(yol.read_bytes()).hexdigest()[:10]


def indir(url):
    for i in range(5):
        try:
            r = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(r, timeout=60) as c:
                return c.read()
        except OSError as e:
            if i == 4 or getattr(e, "code", 0) in (403, 404, 410):
                raise
            time.sleep(6 * (i + 1))


# ---------- görseller: Wikimedia Commons, yalnızca serbest lisans ----------
def lisans_uygun(kod):
    kod = kod.lower()
    if kod.startswith(("pd", "cc0", "cc-pd")):
        return True
    # paylaş-benzer (sa), ticari olmayan (nc), değiştirilemez (nd) kullanılmaz
    return kod.startswith("cc-by") and not re.search(r"-(sa|nc|nd)\b", kod)


def commons(**p):
    p = {"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
         "iiurlwidth": 1920, "maxlag": 5, **p}
    for i in range(4):
        d = json.loads(indir("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p)))
        if "error" not in d:
            break
        print("  Commons:", d["error"].get("code"))
        time.sleep(5 * (i + 1))
    else:
        raise RuntimeError("Wikimedia Commons cevap vermiyor")
    out = []
    for s in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda s: s.get("index", 0)):
        i = (s.get("imageinfo") or [None])[0]
        if not i:
            continue
        m = i.get("extmetadata", {})
        al = lambda a: html.unescape(re.sub(r"<[^>]+>", "", m.get(a, {}).get("value", ""))).strip()
        out.append({"dosya": s["title"], "url": i.get("thumburl") or i["url"], "w": i["width"], "h": i["height"],
                    "mime": i["mime"], "lisans": al("License"), "lisans_ad": al("LicenseShortName"),
                    "yazar": re.sub(r"\s+", " ", al("Artist"))[:80], "sayfa": i["descriptionurl"]})
    return out


def openverse(sorgu):
    """Commons araması meşgulken ikinci kaynak (yalnızca CC0, kamu malı, CC BY)."""
    q = urllib.parse.urlencode({"q": sorgu, "license": "cc0,pdm,by", "page_size": 20, "mature": "false"})
    out = []
    for r in json.loads(indir("https://api.openverse.org/v1/images/?" + q))["results"]:
        lis, ver = r["license"], r.get("license_version") or ""
        out.append({"dosya": f"{r['title'] or 'Untitled'} [{r['id'][:8]}]", "url": r["url"], "w": r.get("width") or 0, "h": r.get("height") or 0,
                    "mime": "image/jpeg", "lisans": {"cc0": "cc0", "pdm": "pd"}.get(lis, f"cc-by-{ver}"),
                    "lisans_ad": {"cc0": "CC0", "pdm": "Public domain"}.get(lis, f"CC BY {ver}"),
                    "yazar": (r.get("creator") or "Unknown")[:80], "sayfa": r["foreign_landing_url"],
                    "yedek": f"https://api.openverse.org/v1/images/{r['id']}/thumb/?full_size=true&compressed=false"})
    return out


ARAMA = KOK / "fotograf" / "arama.json"  # bulunan adaylar; aynı arama tekrar yapılmaz


def adaylar(sorgu):
    bellek = json.loads(ARAMA.read_text(encoding="utf-8")) if ARAMA.exists() else {}
    if sorgu not in bellek:
        uygun = lambda l: [a for a in l if lisans_uygun(a["lisans"]) and min(a["w"], a["h"]) >= 600
                           and a["mime"] in ("image/jpeg", "image/png", "image/tiff")]
        liste = []
        for ad, kaynak in (("commons", lambda: commons(generator="search", gsrnamespace=6, gsrlimit=50, gsrsearch=sorgu + " filetype:bitmap")),
                           ("openverse", lambda: openverse(sorgu))):
            try:
                ham = kaynak()
                liste += uygun(ham)
                print(f"  '{sorgu}' {ad}: {len(ham)} sonuç")
            except (RuntimeError, OSError, KeyError) as e:
                print(f"  '{sorgu}' {ad} olmadı: {e}")
            if len(liste) >= 6:
                break
        if not liste:
            return []
        bellek[sorgu] = liste[:12]
        ARAMA.parent.mkdir(exist_ok=True)
        ARAMA.write_text(json.dumps(bellek, ensure_ascii=False, indent=0), encoding="utf-8")
    return bellek[sorgu]


def resim_indir(a):
    try:
        return resim_ac(indir(a["url"]))
    except OSError:
        if not a.get("yedek"):
            raise
        return resim_ac(indir(a["yedek"]))


def resim_ac(b):
    return ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert("RGB")


def gorsel_bul(sahne, kullanilan):
    if SAHTE:
        n = len(kullanilan)
        r = Image.effect_noise((1600, 1067 if n % 2 else 2000), 60).convert("RGB")
        r = Image.blend(r, Image.new("RGB", r.size, [(90, 60, 30), (30, 70, 90), (60, 80, 40)][n % 3]), .6)
        ImageDraw.Draw(r).ellipse((500, 300, 1100, 900), outline=(240, 220, 180), width=20)
        kullanilan.add(str(n))
        return r, {"dosya": f"deneme{n}", "lisans_ad": "-", "yazar": "-", "sayfa": "-", "lisans": "cc0"}, []
    liste = adaylar(sahne["ara"]) if sahne.get("ara") else []
    if sahne.get("dosya"):
        sec = [a for a in liste if a["dosya"] == sahne["dosya"]] or commons(titles=sahne["dosya"])
        if not sec or not lisans_uygun(sec[0]["lisans"]):
            raise SystemExit(f"Kullanılamaz görsel/lisans: {sahne['dosya']} {sec and sec[0]['lisans']}")
    else:
        sec = [a for a in liste if a["dosya"] not in kullanilan] or liste
        if not sec:
            raise SystemExit(f"Serbest lisanslı görsel yok: {sahne['ara']}")
    for i, a in enumerate(sec):
        try:
            r = resim_indir(a)
            kullanilan.add(a["dosya"])
            return r, a, liste
        except OSError as e:  # bozuk dosya: sıradaki aday
            print(f"  indirilemedi: {a['dosya']}: {e}")
    raise SystemExit(f"Hiçbir aday indirilemedi: {sahne}")


# ---------- ses ----------
def seslendir(metin, ses, hiz):
    global _k
    if SAHTE:
        n = int(HZ * max(1.0, len(metin) * .062))
        return (.2 * np.sin(np.arange(n) * 2 * np.pi * 180 / HZ)).astype(np.float32)
    if _k is None:
        from kokoro_onnx import Kokoro
        _k = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
    a, hz = _k.create(metin, voice=ses, speed=hiz, lang="en-us")
    assert hz == HZ
    a = np.asarray(a, np.float32).reshape(-1)
    i = np.flatnonzero(np.abs(a) > .01)
    assert len(i), f"Boş ses: {metin}"
    return a[max(0, i[0] - 480): i[-1] + 1440]


def muzik(n, tohum, kesimler):
    """Tamamen kodla üretilen gerilimli fon; telif riski yok."""
    r = np.random.default_rng(tohum)
    t = np.arange(n) / HZ
    kok = 55 * 2 ** (r.integers(-3, 4) / 12)
    y = np.zeros(n)
    akor = [[1, 1.5, 2.378, 3], [1, 1.587, 2, 2.997], [1, 1.335, 2.378, 2.67]][r.integers(3)]
    for j, c in enumerate(akor):
        for d in (-.12, .12):
            y += np.sin(2 * np.pi * (kok * c + d) * t + r.random() * 6) * (.5 + .5 * np.sin(2 * np.pi * t / (7 + 2 * j) + j)) / (1 + .7 * j)
    vurus = r.choice([1.0, 1.2, 1.5])
    f = t % vurus
    y += 1.1 * np.sin(2 * np.pi * 48 * f) * np.exp(-f * 9)
    for c in kesimler:  # geçişlerde kısa hava sesi
        i, u = int(c * HZ), int(.45 * HZ)
        a, b = max(0, i - u // 2), min(n, i + u // 2)
        g = np.convolve(r.standard_normal(b - a), np.ones(9) / 9, "same")
        y[a:b] += 2.2 * g * np.hanning(b - a)
    y *= np.minimum(1, t / 1.0) * np.minimum(1, (t[-1] - t) / 1.2)
    return (y / np.abs(y).max()).astype(np.float32)


# ---------- görüntü ----------
def yazi(boy):
    return ImageFont.truetype(str(KOK / "font" / "Poppins-Bold.ttf"), boy)


def sahne_hazirla(r, mod, odak=.5):
    """tam: ekranı kaplar, kamera gezer. genis: yatay fotoğrafın ortası büyük kart.
    kart: bulanık zeminde bütün fotoğraf. odak: konunun yatay yeri (0 sol, 1 sağ)."""
    r = ImageOps.autocontrast(r, cutoff=.3)
    oran = r.width / r.height
    if mod is None:
        mod = "genis" if oran > 1.9 or (oran > 1.2 and r.height < 1000) else "tam"
    if mod in ("kart", "genis"):
        z = ImageOps.fit(r, (270, 480)).filter(ImageFilter.GaussianBlur(12)).resize((1300, 2311))
        z = Image.eval(z, lambda v: int(v * .6))
        if mod == "genis" and oran > .8:  # yalnızca yanlardan kırpar
            g = round(r.height * .8)
            sol = round(min(max(r.width * odak - g / 2, 0), r.width - g))
            r = r.crop((sol, 0, sol + g, r.height))
        k = ImageOps.contain(r, (1160, 1450 if mod == "genis" else 1150), Image.LANCZOS)
        return mod, z, k, odak
    o = max(1240 / r.width, 2204 / r.height)
    b = r.resize((math.ceil(r.width * o), math.ceil(r.height * o)), Image.LANCZOS)
    return mod, b, None, odak


def kare(haz, p, i):
    mod, b, k, odak = haz
    e = p * p * (3 - 2 * p) * .5 + p * .5
    yon = 1 if i % 2 == 0 else -1
    if mod == "tam":
        olc = 1.13 - .13 * e if i % 3 else 1.0 + .13 * e
        vw, vh = 1240 / 1.13 * (1.13 / olc) * .985, 0
        vw = min(vw, b.width); vh = vw * H / W
        if vh > b.height:
            vh = b.height; vw = vh * W / H
        bos = b.width - vw
        gez = min(bos, 620)
        x = min(max(bos * odak + yon * gez * (e - .5), 0), bos)
        y = (b.height - vh) * (.5 + .3 * yon * (e - .5))
        f = b.transform((W, H), Image.AFFINE, (vw / W, 0, x, 0, vh / H, y), Image.BICUBIC)
    else:
        s = .92 + .08 * (e if yon > 0 else 1 - e)
        f = b.transform((W, H), Image.AFFINE, (1, 0, 110 + 90 * yon * (e - .5), 0, 1, 180), Image.BILINEAR)
        kw, kh = k.width * s, k.height * s
        ox, oy = (W - kw) / 2, 800 - kh / 2
        kk = k.transform((W, H), Image.AFFINE, (1 / s, 0, -ox / s, 0, 1 / s, -oy / s), Image.BICUBIC)
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).rectangle((max(0, ox + 1), oy + 1, min(W, ox + kw - 2), oy + kh - 2), fill=255)
        f.paste(kk, (0, 0), m)
    return f


def golge():
    y = np.linspace(0, 1, H)[:, None]
    g = np.clip(1 - .30 * np.clip((.22 - y) / .22, 0, 1) - .55 * np.clip((y - .52) / .3, 0, 1), 0, 1)
    x = np.linspace(-1, 1, W)[None, :]
    g = g * (1 - .22 * x ** 2)
    return (g * 256).astype(np.uint16)[..., None]


def kelime_zamanla(metin, bas, bit):
    ks = metin.split()
    a = np.array([len(re.sub(r"\W", "", k)) + 1.6 + (3 if k[-1] in ".?!" else 2 if k[-1] in ",;:" else 0) for k in ks], float)
    a[-1] -= 3 if ks[-1][-1] in ".?!" else 0
    c = np.concatenate([[0], np.cumsum(a / a.sum())]) * (bit - bas) + bas
    kel = [(k, c[i], c[i + 1]) for i, k in enumerate(ks)]
    grup, g = [], []
    for k in kel:
        g.append(k)
        if len(g) == 3 or k[0][-1] in ".?!,;:" or sum(len(x[0]) for x in g) > 15:
            grup.append(g); g = []
    if g:
        grup.append(g)
    return grup


def altyazi(d, grup, t):
    boy = 92
    while True:
        f = yazi(boy)
        gen = [d.textlength(k[0], font=f) for k in grup]
        b = d.textlength(" ", font=f)
        top = sum(gen) + b * (len(gen) - 1)
        if top <= 930 or boy < 50:
            break
        boy -= 6
    x = (W - top) / 2
    for (k, a, z), g in zip(grup, gen):
        d.text((x, 1330), k, font=f, fill=SARI if a <= t < z else BEYAZ, stroke_width=8, stroke_fill=(0, 0, 0), anchor="ls")
        x += g + b


def vurgu_ciz(f, metin, q):
    """Önemli sayı/kelime: üstte büyür."""
    s = min(1, q / .18)
    boy = int(150 * (.7 + .3 * s))
    d = ImageDraw.Draw(f)
    while d.textlength(metin, font=yazi(boy)) > 940:
        boy -= 6
    d.text((W / 2, 330), metin, font=yazi(boy), fill=SARI, stroke_width=10, stroke_fill=(0, 0, 0), anchor="mm")


def kapanis(f, q, soz):
    k = min(1, q / .35)
    f = Image.blend(f, Image.new("RGB", f.size, (6, 8, 14)), .78 * k)
    d = ImageDraw.Draw(f)
    r = lambda c: tuple(int(v * k) for v in c)
    d.text((W / 2, 840), "STILL UNKNOWN", font=yazi(112), fill=r(SARI), anchor="mm")
    d.text((W / 2, 980), soz, font=yazi(56), fill=r(BEYAZ), anchor="mm")
    return f


def calistir(*k, **a):
    return subprocess.run([str(x) for x in k], check=True, capture_output=True, text=True, **a)


def dogrula(v, sure):
    """Bitmiş videoyu ölçer; sorun varsa durdurur."""
    p = json.loads(calistir("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", v).stdout)
    g = next(s for s in p["streams"] if s["codec_type"] == "video")
    s = next(s for s in p["streams"] if s["codec_type"] == "audio")
    gercek = float(p["format"]["duration"])
    err = calistir("ffmpeg", "-hide_banner", "-i", v, "-vf", "blackdetect=d=0.4:pix_th=0.05,freezedetect=n=0.0003:d=2.5",
                   "-af", "ebur128", "-f", "null", "-").stderr
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])
    sorun = []
    if (g["width"], g["height"]) != (W, H): sorun.append("boyut yanlış")
    if not 15 <= gercek <= 59: sorun.append(f"süre {gercek:.1f} sn")
    if abs(gercek - sure) > .5: sorun.append("ses/görüntü süresi uyuşmuyor")
    if "black_start" in err: sorun.append("siyah ekran var")
    if "freeze_start" in err: sorun.append("donmuş görüntü var")
    if not -17 <= lufs <= -11: sorun.append(f"ses seviyesi {lufs} LUFS")
    if os.path.getsize(v) > 19.5e6: sorun.append("dosya 19,5 MB üstü")
    if sorun:
        raise SystemExit(f"KONTROL BAŞARISIZ {v.name}: " + "; ".join(sorun))
    return {"sure": round(gercek, 1), "lufs": lufs, "ses": s["codec_name"]}


def uret(yol):
    ic, slug, ozet = json.loads(yol.read_text(encoding="utf-8")), yol.stem, ozet_al(yol)
    for a in ("baslik", "aciklama", "etiketler", "kaynaklar", "sahneler"):
        assert ic.get(a), f"{slug}: {a} eksik"
    assert len(ic["baslik"]) <= 100 and not set("<>") & set(ic["baslik"])
    CIKTI.mkdir(exist_ok=True)
    eksik = [s["ara"] for s in ic["sahneler"] if not SAHTE and s.get("ara") and not adaylar(s["ara"])]
    if eksik:  # bulunanlar önbellekte kalır, sonraki çalışmada yalnızca bunlar aranır
        raise SystemExit(f"Fotoğraf bulunamadı, aramayı değiştir: {eksik}")
    kullanilan, gor, parca, t = set(), [], [np.zeros(int(.1 * HZ), np.float32)], .1
    for i, s in enumerate(ic["sahneler"]):
        r, bilgi, liste = gorsel_bul(s, kullanilan)
        ses = seslendir(s["soz"], ic.get("ses", "am_michael"), ic.get("hiz", 1.05))
        bos = s.get("bosluk", .22)
        gor.append({"s": s, "haz": sahne_hazirla(r, s.get("mod"), s.get("odak", .5)), "bilgi": bilgi, "liste": liste,
                    "bas": 0 if i == 0 else t - .08, "gr": kelime_zamanla(s["soz"], t, t + len(ses) / HZ)})
        parca += [ses, np.zeros(int(bos * HZ), np.float32)]
        t += len(ses) / HZ + bos
        gor[-1]["bit"] = t - .08
        print(f"  {i+1}. {bilgi['dosya']} [{bilgi['lisans_ad']}]")
    kap = t
    t += KAPANIS
    gor[-1]["bit"] = t
    parca.append(np.zeros(int(KAPANIS * HZ), np.float32))
    x = np.concatenate(parca)
    m = muzik(len(x), int(ozet, 16) % 2 ** 32, [g["bas"] for g in gor[1:]] + [kap])
    import wave
    ham = np.clip(x / max(np.abs(x).max(), .01) * .85 + m * .11, -1, 1)
    w = CIKTI / f"{slug}.wav"
    with wave.open(str(w), "wb") as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(HZ)
        o.writeframes((ham * 32767).astype("<i2").tobytes())
    v = CIKTI / f"{slug}-{ozet}.mp4"
    n = round(t * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", str(w), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "20", "-maxrate", "3400k", "-bufsize", "6800k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                           "-movflags", "+faststart", "-t", f"{t:.3f}", str(v)], stdin=subprocess.PIPE)
    g_ = golge()
    orta = {round((g["bas"] + min(g["bit"], kap)) / 2 * FPS): i for i, g in enumerate(gor)}
    orta[n - 12] = "son"
    kucuk = []
    for j in range(n):
        z = j / FPS
        i = next((i for i, g in enumerate(gor) if z < g["bit"]), len(gor) - 1)
        g = gor[i]
        f = kare(g["haz"], min(1, (z - g["bas"]) / (g["bit"] - g["bas"])), i)
        q = z - g["bas"]
        if i and q < .16:  # kısa yumuşak geçiş
            o = gor[i - 1]
            f = Image.blend(kare(o["haz"], 1, i - 1), f, q / .16)
        f = Image.fromarray(((np.asarray(f, np.uint16) * g_) >> 8).astype(np.uint8))
        if z < kap:
            if g["s"].get("vurgu"):
                vurgu_ciz(f, g["s"]["vurgu"], q)
            for gr in g["gr"]:
                if gr[0][1] <= z < gr[-1][2] + .12 and not any(h[0][1] <= z for h in g["gr"] if h[0][1] > gr[0][1]):
                    altyazi(ImageDraw.Draw(f), gr, z)
        else:
            f = kapanis(f, z - kap, ic.get("kapanis", "Follow for the next mystery"))
        if j in orta:
            kucuk.append(f.resize((270, 480)))
        ff.stdin.write(f.tobytes())
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg hatası")
    olcum = dogrula(v, t)
    # kontrol sayfaları
    (KOK / "kontrol").mkdir(exist_ok=True)
    ss = Image.new("RGB", (6 * 270, math.ceil(len(kucuk) / 6) * 480))
    for i, r in enumerate(kucuk):
        ss.paste(r, (i % 6 * 270, i // 6 * 480))
    ss.save(KOK / "kontrol" / f"{slug}.jpg", quality=80)
    if any(g["liste"] for g in gor):  # her sahne için diğer aday fotoğraflar
        ad = Image.new("RGB", (12 * 240, len(gor) * 200), (20, 20, 20))
        d = ImageDraw.Draw(ad)
        for i, g in enumerate(gor):
            for j, a in enumerate(g["liste"]):
                try:
                    k = resim_indir({**a, "url": re.sub(r"/\d+px-", "/250px-", a["url"])})
                    k.thumbnail((236, 176)); ad.paste(k, (j * 240, i * 200 + 20))
                except (OSError, ValueError):
                    pass
                d.text((j * 240 + 2, i * 200 + 4), f"{i+1}.{j+1} {a['dosya'].removeprefix('File:')[:33]}".encode("ascii", "replace").decode(), fill=(255, 255, 0))
        ad.save(KOK / "kontrol" / f"{slug}-adaylar.jpg", quality=75)
    kunye = [{"sahne": i + 1, "soz": g["s"]["soz"], "bas": round(g["bas"], 2), **{a: g["bilgi"][a] for a in ("dosya", "lisans_ad", "yazar", "sayfa")},
              "adaylar": [a["dosya"] for a in g["liste"]]} for i, g in enumerate(gor)]
    son = {"ozet": ozet, "video": v.name, **olcum, "kunye": kunye}
    (KOK / "kontrol" / f"{slug}.json").write_text(json.dumps(son, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Tamam: {slug} {olcum}")


if __name__ == "__main__":
    hata = 0
    for yol in sorted((KOK / "icerik").glob("*.json")):
        if len(sys.argv) > 1 and yol.stem not in sys.argv[1:]:
            continue
        k = KOK / "kontrol" / f"{yol.stem}.json"
        if k.exists() and json.loads(k.read_text(encoding="utf-8"))["ozet"] == ozet_al(yol):
            continue
        print("Üretiliyor:", yol.stem)
        try:
            uret(yol)
        except (SystemExit, Exception) as e:  # biri bozuksa diğerleri sürsün
            print(f"::error::{yol.stem}: {e}"); hata = 1
    sys.exit(hata)
