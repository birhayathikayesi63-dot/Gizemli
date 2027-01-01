"""Çocuk kanalı denemesi: ana video motorunu renkli tasarım, küçük karakter ve Türkçe sesle kullanır. Hiçbir yere yayınlamaz."""
import difflib, hashlib, json, math, pathlib, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
KOK = pathlib.Path(__file__).parent
sys.path.insert(0, str(KOK.parent))
import uret as u

FONT = KOK.parent / "font" / "Poppins-Bold.ttf"
u.KOK, u.CIKTI = KOK, KOK / "cikti"
u.SARI = (255, 221, 64)
u.yazi = lambda b: ImageFont.truetype(str(FONT), b)
u.golge = lambda: np.full((u.H, u.W, 1), 256, np.uint16)
RENK = [((255, 176, 197), (255, 111, 145)), ((150, 222, 255), (64, 156, 255)), ((190, 240, 170), (72, 190, 120)), ((255, 226, 140), (255, 168, 66))]
_sayac = [0, 0]
LACI = (28, 60, 84)
SAHNE, SIRADAKI = [], [""]
_commons = u.commons
u.commons = lambda **p: _commons(**{"iiurlwidth": 3840, **p})  # yakın kadrajda netlik


def zemin(n):
    a, b = (np.array(c, float) for c in RENK[n % 4])
    y = np.linspace(0, 1, 2311)[:, None, None]
    r = Image.fromarray(np.broadcast_to(a * (1 - y) + b * y, (2311, 1300, 3)).astype(np.uint8).copy())
    k = Image.new("RGBA", r.size); d = ImageDraw.Draw(k); g = np.random.default_rng(n)
    for _ in range(26):
        x, yy, c = g.integers(0, 1300), g.integers(0, 2311), g.integers(20, 100)
        d.ellipse((x - c, yy - c, x + c, yy + c), fill=(255, 255, 255, 46))
    r.paste(k, (0, 0), k)
    return r


def sahne_hazirla(r, mod):
    n = _sayac[1]; _sayac[1] += 1
    sh = SAHNE[n]
    if "kirp" in sh:
        a, b, c, e = sh["kirp"]; r = r.crop((int(a * r.width), int(b * r.height), int(c * r.width), int(e * r.height)))
    if mod == "tam":
        if "odak" in sh and r.width > r.height * .65:  # konu kadrajın ortasında kalsın
            g = int(r.height * .62); x = int(min(max(0, sh["odak"] * r.width - g / 2), r.width - g))
            r = r.crop((x, 0, x + g, r.height))
        return _eski_hazirla(r, mod)
    if mod == "soru":
        return "soru", zemin(n), None
    r = ImageOps.contain(ImageOps.autocontrast(r, cutoff=.3), (980, 900), Image.LANCZOS)
    gri = Image.blend(ImageOps.grayscale(r).convert("RGB"), Image.new("RGB", r.size, (176, 176, 176)), .18) if sh.get("efekt") else None
    return "kart", zemin(n), (r, gri)


def cerceve(k):
    return ImageOps.expand(k, 20, (255, 255, 255))


def simge(ad):
    im = Image.new("RGBA", (200, 200)); d = ImageDraw.Draw(im)
    if ad[0] == "#":
        d.polygon([(100, 14), (44, 112), (156, 112)], fill=ad); d.ellipse((38, 72, 162, 190), fill=ad)
        d.arc((62, 98, 138, 168), 100, 180, fill=(255, 255, 255), width=10)
    elif ad == "GÜNEŞ":
        for j in range(12):
            c, s_ = math.cos(j * math.pi / 6), math.sin(j * math.pi / 6)
            d.line((100 + 62 * c, 100 + 62 * s_, 100 + 90 * c, 100 + 90 * s_), fill=(255, 160, 40), width=12)
        d.ellipse((48, 48, 152, 152), fill=(255, 205, 60), outline=(255, 160, 40), width=7)
    elif ad == "YAĞMUR":
        d.polygon([(100, 14), (44, 112), (156, 112)], fill=(70, 160, 255)); d.ellipse((38, 72, 162, 190), fill=(70, 160, 255))
        d.arc((62, 98, 138, 168), 100, 180, fill=(255, 255, 255), width=10)
    else:
        for x in (66, 100, 134):
            d.arc((x - 16, 18, x + 16, 74), 100, 260, fill=(170, 170, 180), width=8)
        d.ellipse((22, 72, 178, 118), fill=(255, 150, 120), outline=LACI, width=7)
        d.pieslice((22, 20, 178, 176), 0, 180, fill=(240, 90, 110), outline=LACI, width=7); d.rectangle((70, 172, 130, 186), fill=LACI)
    return im


def soru_kare(z, p, sh, son):
    """Üç seçenek sırayla zıplar, konuşma bitince 3-2-1 sayar."""
    f = z.crop((110, 180, 110 + u.W, 180 + u.H)).copy(); d = ImageDraw.Draw(f)
    d.text((u.W / 2, 250), sh.get("ust", "SENCE NEDEN?"), font=u.yazi(104), fill=u.BEYAZ, stroke_width=11, stroke_fill=LACI, anchor="mm")
    sec = sh.get("secenek") or [["GÜNEŞ"] * 2, ["YAĞMUR"] * 2, ["YEMEK"] * 2]
    for j, ((ad, im), bas) in enumerate(zip(sec, (.28 * son, .46 * son, .66 * son))):
        q = (p - bas) / .06
        if q <= 0: continue
        s_ = min(1, q) * (1 + .12 * math.sin(min(1, q) * math.pi))
        w, h, y = 780 * s_, 230 * s_, 460 + j * 270
        d.rounded_rectangle((u.W / 2 - w / 2, y - h / 2, u.W / 2 + w / 2, y + h / 2), 60, fill=(255, 255, 255), outline=LACI, width=9)
        if q >= 1:
            ik = simge(im).resize((170, 170), Image.LANCZOS); f.paste(ik, (195, y - 85), ik)
            d.text((620, y), ad, font=u.yazi(96), fill=LACI, anchor="mm")
    if p > son:
        q = (p - son) / (1 - son) * 3; n = 3 - min(2, int(q)); g = 1.35 - .35 * min(1, (q % 1) / .3)
        r = 125 * g
        d.ellipse((800 - r, 1560 - r, 800 + r, 1560 + r), fill=u.SARI, outline=LACI, width=12)
        d.text((800, 1560), str(n), font=u.yazi(int(150 * g)), fill=LACI, anchor="mm")
    return f


def kalpler(f, n, t, dur):
    """Atan kalpler; dur=1 olunca grileşip durur."""
    renk = tuple(int(a * (1 - dur) + b * dur) for a, b in zip((255, 64, 92), (150, 155, 165)))
    bas = {3: (-1, 0, 1), 2: (-.5, .5), 1: (0,)}[n]; taban = 150 if n == 1 else 112
    for j, x in enumerate(bas):
        v = (t * 1.5 + j * .12) % 1
        b = taban * (1 + .16 * (1 - dur) * (math.exp(-v * 9) + .6 * math.exp(-((v - .28) * 9) ** 2)))
        q = np.linspace(0, 2 * np.pi, 60); X = 16 * np.sin(q) ** 3; Y = 13 * np.cos(q) - 5 * np.cos(2 * q) - 2 * np.cos(3 * q) - np.cos(4 * q)
        cx, cy = u.W / 2 + x * 270, 300
        d = ImageDraw.Draw(f); pt = lambda o: [(cx + xx * o / 16, cy - yy * o / 16) for xx, yy in zip(X, Y)]
        d.polygon(pt(b + 20), fill=(255, 255, 255)); d.polygon(pt(b), fill=renk)
        d.ellipse((cx - b * .62, cy - b * .55, cx - b * .3, cy - b * .28), fill=(255, 255, 255))
_eski_hazirla, _eski_kare = u.sahne_hazirla, u.kare
u.sahne_hazirla = sahne_hazirla


def karakter(agiz, goz):
    """Pofu: kendi çizimimiz, yuvarlak turkuaz meraklı dost."""
    im = Image.new("RGBA", (640, 720)); d = ImageDraw.Draw(im); K = (28, 60, 84)
    d.line((320, 170, 320, 90), fill=K, width=14)
    d.ellipse((322, 40, 420, 104), fill=(110, 200, 90), outline=K, width=9); d.ellipse((222, 50, 318, 110), fill=(140, 220, 110), outline=K, width=9)
    d.ellipse((170, 630, 290, 700), fill=(255, 176, 66), outline=K, width=10); d.ellipse((350, 630, 470, 700), fill=(255, 176, 66), outline=K, width=10)
    d.ellipse((70, 150, 570, 660), fill=(72, 207, 203), outline=K, width=14)
    d.ellipse((170, 390, 470, 640), fill=(200, 246, 240))
    for x in (225, 415):
        if goz:
            d.arc((x - 62, 270, x + 62, 370), 200, 340, fill=K, width=14)
        else:
            d.ellipse((x - 72, 240, x + 72, 396), fill=(255, 255, 255), outline=K, width=10)
            d.ellipse((x - 34, 284, x + 38, 364), fill=K); d.ellipse((x - 14, 296, x + 12, 322), fill=(255, 255, 255))
    d.ellipse((112, 392, 176, 432), fill=(255, 150, 165)); d.ellipse((464, 392, 528, 432), fill=(255, 150, 165))
    if agiz:
        d.ellipse((276, 420, 364, 430 + 34 * agiz), fill=(190, 52, 72), outline=K, width=9)
    else:
        d.arc((262, 380, 378, 458), 20, 160, fill=K, width=12)
    return im.resize((288, 324), Image.LANCZOS)


KAR = {(a, g): karakter(a, g) for a in range(3) for g in (0, 1)}


def sus_kisalt(a, en_cok=.16):
    """Cümle içindeki uzun sessizlikleri kısaltır."""
    n = int(.02 * u.HZ); g = np.array([np.abs(a[j:j + n]).max() for j in range(0, len(a), n)]); esik = .025 * np.abs(a).max()
    tut, sus = [], 0
    for j, v in enumerate(g):
        sus = 0 if v > esik else sus + 1
        if sus * .02 <= en_cok: tut.append(a[j * n:(j + 1) * n])
    return np.concatenate(tut)


SURE = []
_kelime = u.kelime_zamanla


def kelime_zamanla(metin, bas, bit):
    SURE.append(bit - bas)
    return _kelime(metin, bas, bit)


u.kelime_zamanla = kelime_zamanla


def kare(haz, p, i):
    mod, z, k = haz
    if mod == "soru":
        f = soru_kare(z, p, SAHNE[i], SURE[i] / (SURE[i] + SAHNE[i]["bosluk"]))
    else:
        if mod == "kart":
            k, gri = k
            if gri:
                w, h = k.size; e = min(1, max(0, (p - .30) / .55)); y = np.linspace(1, 0, h)[:, None]
                m = np.clip((e * 1.25 - y) / .25, 0, 1)  # renk aşağıdan yukarı dolar
                m = Image.fromarray((np.broadcast_to(m, (h, w)) * 255).astype(np.uint8))
                k = Image.composite(k, gri, m) if SAHNE[i]["efekt"] == "pembe" else Image.composite(gri, k, m)
            haz = (mod, z, cerceve(k))
        f = _eski_kare(haz, p, i)
    _sayac[0] += 1; t = _sayac[0] / u.FPS
    if SAHNE[i].get("kalp"):
        kalpler(f, SAHNE[i]["kalp"], t, min(1, max(0, (p - .72) / .1)) if SAHNE[i].get("dur") else 0)
    a = int(1.5 + 1.5 * math.sin(t * 17) * math.cos(t * 5.3)) % 3
    zip_ = 110 * math.sin(math.pi * p / .16) if p < .16 else 0  # her sahnede sevinçle zıplar
    k = KAR[(a, t % 3.4 < .14)].rotate(4 * math.sin(t * 2.6) + zip_ / 9, resample=Image.BICUBIC)
    f.paste(k, (60, int(1400 - 14 * abs(math.sin(t * 4.2)) - zip_)), k)
    return f


u.kare = kare


def kapanis(f, q):
    k = min(1, q / .3)
    f = Image.blend(f, zemin(1).crop((0, 0, u.W, u.H)), k)
    d = ImageDraw.Draw(f)
    if k > .5:
        d.text((u.W / 2, 560), "MERAKLI", font=u.yazi(150), fill=u.BEYAZ, stroke_width=12, stroke_fill=(28, 60, 84), anchor="mm")
        d.text((u.W / 2, 720), "SORULAR", font=u.yazi(150), fill=u.SARI, stroke_width=12, stroke_fill=(28, 60, 84), anchor="mm")
        d.text((u.W / 2, 1410), "Sıradaki soru:", font=u.yazi(60), fill=u.SARI, stroke_width=7, stroke_fill=LACI, anchor="mm")
        d.text((u.W / 2, 1500), SIRADAKI[0], font=u.yazi(56), fill=u.BEYAZ, stroke_width=7, stroke_fill=(28, 60, 84), anchor="mm")
    b = KAR[(1, 0)].resize((480, 540), Image.LANCZOS)
    f.paste(b, (300, int(850 - 30 * abs(math.sin(q * 5)))), b)
    return f


u.kapanis = kapanis


def muzik(n, tohum, kesimler):
    """Kodla üretilen neşeli, yumuşak marimba; telif riski yok."""
    y = np.zeros(n + u.HZ * 2); r = np.random.default_rng(7); vur = 60 / 108 / 2
    akor = [[60, 64, 67, 72], [57, 60, 64, 69], [65, 69, 72, 77], [67, 71, 74, 79]]
    for j in range(int(n / u.HZ / vur)):
        a = akor[j // 8 % 4]; b = int(j * vur * u.HZ); t = np.arange(int(.7 * u.HZ)) / u.HZ
        for nota, g in ((a[[0, 2, 1, 3, 2, 3, 1, 2][j % 8]] + 12, .55 if r.random() < .85 else 0), (a[0] - 12, .7 if j % 4 == 0 else 0)):
            h = 440 * 2 ** ((nota - 69) / 12)
            y[b:b + len(t)] += g * (np.sin(2 * np.pi * h * t) + .25 * np.sin(8 * np.pi * h * t) * np.exp(-t * 14)) * np.exp(-t * 6.5) * np.minimum(1, t / .004)
    y = y[:n]
    for c in kesimler:  # küçük "pop"
        b = int(c * u.HZ); t = np.arange(int(.09 * u.HZ)) / u.HZ; m = min(len(t), n - b)
        y[b:b + m] += (.8 * np.sin(2 * np.pi * (420 * t + 3200 * t ** 2)) * np.exp(-t * 32))[:m]
    def cal(an, hz, sure, guc):
        b = int(an * u.HZ); t = np.arange(int(sure * u.HZ)) / u.HZ; m = min(len(t), n - b)
        y[b:b + m] += (guc * np.sin(2 * np.pi * hz * t) * np.exp(-t * 5 / sure) * np.minimum(1, t / .003))[:m]
    for j, sh in enumerate(SAHNE):
        if sh["mod"] == "soru":
            for q in range(3): cal(kesimler[j] - sh["bosluk"] * (1 - q / 3) + .08, 880, .12, 1.4)  # tik tak
            for q, h in enumerate((784, 988, 1319)): cal(kesimler[j] + q * .09, h, .6, 1.3)  # doğru cevap
        if sh.get("efekt") == "pembe":
            for q in range(9): cal(kesimler[j - 1] + .9 + q * .16, 523 * 2 ** ([0, 2, 4, 7, 9, 12, 14, 16, 19][q] / 12), .4, .7)
    y *= np.minimum(1, (n - np.arange(n)) / u.HZ)
    return (y / np.abs(y).max()).astype(np.float32)


u.muzik = muzik

if not u.SAHTE:
    import torch
    _yukle = torch.load
    torch.load = lambda *a, **k: _yukle(*a, **{**k, "map_location": "cpu"})  # kütüphane ekran kartı arıyor
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    from faster_whisper import WhisperModel
    import inspect, urllib.request
    ek = {"t3_model": "v3"} if "t3_model" in inspect.signature(ChatterboxMultilingualTTS.from_pretrained).parameters else {}
    print("  ses modeli", ek or "standart")
    tts, kulak = ChatterboxMultilingualTTS.from_pretrained(device="cpu", **ek), WhisperModel("small", device="cpu", compute_type="int8")
    ORNEK = "turkce-ornek.flac"  # modeli yapan firmanın kendi Türkçe örnek konuşmacısı: yabancı aksanı önler
    urllib.request.urlretrieve("https://storage.googleapis.com/chatterbox-demo-samples/mtl_prompts/tr_m.flac", ORNEK)
    tts.prepare_conditionals(ORNEK, exaggeration=.55)
    sade = lambda s: re.sub(r"[^\w ]", "", s.replace("I", "ı").replace("İ", "i").lower())

    def seslendir(metin, ses, hiz):
        """Her cümleyi birkaç kez okutur, geri dinleyip en temiz olanı seçer; beğenileni saklar."""
        yol = KOK / "ses" / (hashlib.sha256(("tr_m|" + metin).encode()).hexdigest()[:12] + ".npz")
        if yol.exists():
            return np.load(yol)["a"].astype(np.float32) / 32767
        en = (0, None)
        for tohum in (11, 22, 33, 44, 55):
            torch.manual_seed(tohum)
            a = tts.generate(metin, language_id="tr", exaggeration=.55, cfg_weight=.5).squeeze(0).numpy().astype(np.float32)
            i = np.flatnonzero(np.abs(a) > .02); a = a[max(0, i[0] - 480): i[-1] + 1440]
            duy = " ".join(s.text for s in kulak.transcribe(np.interp(np.arange(0, len(a), 1.5), np.arange(len(a)), a).astype(np.float32), language="tr", beam_size=5)[0])
            puan = difflib.SequenceMatcher(None, sade(metin), sade(duy.replace("2-3", "iki üç"))).ratio()
            sn = len(a) / u.HZ
            if sn > len(metin) * .095 + .8: puan -= .15  # sonuna gereksiz ses eklemiş
            print(f"  ses {puan:.2f} {sn:.1f}sn | {duy.strip()}", flush=True)
            if puan > en[0]: en = (puan, a)
            if puan > .985: break
        assert en[0] > .8, f"ses anlaşılmadı: {metin}"
        a = en[1] / np.abs(en[1]).max() * .8
        yol.parent.mkdir(exist_ok=True); np.savez_compressed(yol, a=(a * 32767).astype(np.int16))
        return a

    u.seslendir = seslendir

_ses = u.seslendir
u.seslendir = lambda *k: sus_kisalt(_ses(*k))

if __name__ == "__main__":
    for y in sorted((KOK / "icerik").glob("*.json")):
        if sys.argv[1:] and y.stem not in sys.argv[1:]: continue
        ic = json.loads(y.read_text(encoding="utf-8"))
        SAHNE[:] = ic["sahneler"]; SURE.clear(); SIRADAKI[0] = ic.get("siradaki", ""); _sayac[:] = [0, 0]
        u.uret(y)
