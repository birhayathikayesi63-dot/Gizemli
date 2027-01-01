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
u.SON = 1.5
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


IKINCI = {}


def odakla(r, odak):
    """Konu dikey kadrajın ortasında kalsın."""
    if r.width <= r.height * .65: return r
    g = int(r.height * .62); x = int(min(max(0, odak * r.width - g / 2), r.width - g))
    return r.crop((x, 0, x + g, r.height))


def sahne_hazirla(r, mod, *_):
    n = _sayac[1]; _sayac[1] += 1
    sh = SAHNE[n]
    if "ikinci" in sh:  # cümlenin ortasında dönüşecek fotoğraf
        r2 = u.gorsel_bul({"dosya": sh["ikinci"]}, set())[0]
        IKINCI[n] = _eski_hazirla(odakla(r2, sh.get("odak2", .5)), "tam")
    if "kirp" in sh:
        a, b, c, e = sh["kirp"]; r = r.crop((int(a * r.width), int(b * r.height), int(c * r.width), int(e * r.height)))
    if mod == "tam":
        return _eski_hazirla(odakla(r, sh["odak"]) if "odak" in sh else r, mod)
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


def soru_kare(z, p, sh, son, anlar):
    """Üç seçenek sırayla zıplar, konuşma bitince 3-2-1 sayar."""
    f = z.crop((110, 180, 110 + u.W, 180 + u.H)).copy(); d = ImageDraw.Draw(f)
    d.text((u.W / 2, 250), sh.get("ust", "SENCE NEDEN?"), font=u.yazi(104), fill=u.BEYAZ, stroke_width=11, stroke_fill=LACI, anchor="mm")
    sec = sh.get("secenek") or [["GÜNEŞ"] * 2, ["YAĞMUR"] * 2, ["YEMEK"] * 2]
    for j, ((ad, im), bas) in enumerate(zip(sec, anlar)):
        q = (p - bas) / .06
        if q <= 0:  # söylenene kadar kapalı kart
            y = 460 + j * 270; d.rounded_rectangle((170, y - 105, 910, y + 105), 60, fill=(214, 238, 255), outline=LACI, width=9)
            d.text((540, y), "?", font=u.yazi(130), fill=(64, 156, 255), anchor="mm"); continue
        q = .7 + .3 * q
        s_ = min(1, q) * (1 + .12 * math.sin(min(1, q) * math.pi))
        w, h, y = 780 * s_, 230 * s_, 460 + j * 270
        d.rounded_rectangle((u.W / 2 - w / 2, y - h / 2, u.W / 2 + w / 2, y + h / 2), 60, fill=(255, 255, 255), outline=LACI, width=9)
        if q >= 1:
            boy = 96  # simge boşsa yazı ortada
            if im: ik = simge(im).resize((170, 170), Image.LANCZOS); f.paste(ik, (195, y - 85), ik)
            while d.textlength(ad, font=u.yazi(boy)) > (530 if im else 690): boy -= 4
            d.text((620 if im else 540, y), ad, font=u.yazi(boy), fill=LACI, anchor="mm")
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
        d.ellipse((276, 420, 364, 432 + 26 * agiz), fill=(190, 52, 72), outline=K, width=9)
    else:
        d.arc((262, 380, 378, 458), 20, 160, fill=K, width=12)
    return im.resize((352, 396), Image.LANCZOS)


KAR = {(a, g): karakter(a, g) for a in range(4) for g in (0, 1)}


def sus_kisalt(a, en_cok=.16):
    """Cümle içindeki uzun sessizlikleri kısaltır."""
    n = int(.02 * u.HZ); g = np.array([np.abs(a[j:j + n]).max() for j in range(0, len(a), n)]); esik = .025 * np.abs(a).max()
    tut, sus = [], 0
    for j, v in enumerate(g):
        sus = 0 if v > esik else sus + 1
        if sus * .02 <= en_cok: tut.append(a[j * n:(j + 1) * n])
    return np.concatenate(tut)


SURE, ZAMAN, KELIME, AGIZ = [], [], [], []


def kelime_zamanla(metin, bas, bit):
    """Altyazıyı, sesten ölçülen gerçek kelime anlarına göre böler."""
    i = len(SURE); SURE.append(bit - bas); sh = SAHNE[i]
    ZAMAN.append((0 if i == 0 else bas - .08, bit + sh["bosluk"] - .08 + (u.SON + .08 if i == len(SAHNE) - 1 else 0), bas))
    grup, g = [], []
    for k, a, z in KELIME[i]:
        if g and (len(g) == 3 or g[-1][0][-1] in ".?!,;:" or sum(len(x[0]) for x in g) + len(k) > 16):
            grup.append(g); g = []
        g.append((k, bas + a, bas + z))
    return grup + [g]


u.kelime_zamanla = kelime_zamanla


def soyle_an(i, kok):
    """Bir kelimenin sahne içindeki yeri (0-1)."""
    b, z, ses = ZAMAN[i]
    return next((ses + a - .05 - b) / (z - b) for k, a, _ in KELIME[i] if sade(k).startswith(sade(kok)))


def donusum(f, i, p):
    """Açılış: gri yavru, söz "pembe"ye gelince renkli daireyle yetişkin flamingoya döner."""
    an = soyle_an(i, SAHNE[i]["donus"]); b, z, _ = ZAMAN[i]; q = (p - an) * (z - b)
    if q > 0:
        yeni = _eski_kare(IKINCI[i], min(1, q / 2), i + 1)
        rr = int(2100 * min(1, q / .38) ** 1.6); m = Image.new("L", f.size); ImageDraw.Draw(m).ellipse((540 - rr, 700 - rr, 540 + rr, 700 + rr), fill=255)
        h = Image.new("L", f.size); ImageDraw.Draw(h).ellipse((510 - rr, 670 - rr, 570 + rr, 730 + rr), fill=255)
        f.paste((255, 255, 255), (0, 0), h); f.paste(yeni, (0, 0), m)
    ad, renk, v = ("PEMBE!", (255, 120, 165), q) if q > .12 else ("GRİ", (214, 218, 226), p * (z - b) + .2)
    boy = int(190 * (1 + .35 * math.exp(-max(0, v) * 9) * math.cos(v * 22)))
    ImageDraw.Draw(f).text((u.W / 2 if q > .12 else 770, 270), ad, font=u.yazi(boy), fill=renk, stroke_width=14, stroke_fill=(255, 255, 255) if q > .12 else LACI, anchor="mm")
    return f


def kare(haz, p, i):
    mod, z, k = haz[:3]; bas, bit, ses = ZAMAN[i]; t = bas + p * (bit - bas)
    if mod == "soru":
        sh = SAHNE[i]; son = (ses + SURE[i] - bas) / (bit - bas)
        f = soru_kare(z, p, sh, son, [soyle_an(i, a[0]) for a in sh.get("secenek") or [["güneş"], ["yağmur"], ["yemek"]]])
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
        if i in IKINCI: f = donusum(f, i, p)
    if SAHNE[i].get("parla"):  # büyük yazı, kelime söylenince çıkar (cevap önceden görünmesin)
        ad, kok, y = (SAHNE[i]["parla"] + [330])[:3]; q = (p - soyle_an(i, kok)) * (bit - bas)
        if q > 0:
            d = ImageDraw.Draw(f); boy = int(150 * (1 + .3 * math.exp(-q * 9) * math.cos(q * 22)))
            while d.textlength(ad, font=u.yazi(boy)) > 940: boy -= 6
            d.text((u.W / 2, y), ad, font=u.yazi(boy), fill=u.SARI, stroke_width=12, stroke_fill=LACI, anchor="mm")
    if SAHNE[i].get("kalp"):
        kalpler(f, SAHNE[i]["kalp"], t, min(1, max(0, (p - soyle_an(i, "durur")) * (bit - bas) / .35)) if SAHNE[i].get("dur") else 0)
    j = int((t - ses) * u.FPS); a = int(AGIZ[i][j]) if 0 <= j < len(AGIZ[i]) else 0
    q = (t - bas) / .45; zip_ = 62 * math.sin(math.pi * q) if q < 1 and i else 0  # her sahnede sevinçle zıplar
    k = KAR[(a, t % 3.4 < .14)].rotate(4 * math.sin(t * 2.6) + zip_ / 9, resample=Image.BICUBIC)
    f.paste(k, (36, int(1372 - 12 * abs(math.sin(t * 4.2)) - zip_)), k)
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
        if "ikinci" in sh:
            an = ZAMAN[j][0] + soyle_an(j, sh["donus"]) * (ZAMAN[j][1] - ZAMAN[j][0])
            for q, h in enumerate((523, 659, 784, 1047, 1319)): cal(an + q * .06, h, .5, 1.2)
        if sh.get("efekt") == "pembe":
            for q in range(9): cal(kesimler[j - 1] + .9 + q * .16, 523 * 2 ** ([0, 2, 4, 7, 9, 12, 14, 16, 19][q] / 12), .4, .7)
    y *= np.minimum(1, (n - np.arange(n)) / u.HZ)
    return (y / np.abs(y).max()).astype(np.float32)


u.muzik = muzik

sade = lambda s: re.sub(r"[^\w ]", "", s.replace("I", "ı").replace("İ", "i").lower())


def dinle(a):
    """Sesteki kelimelerin gerçek zamanı."""
    if u.SAHTE:  # internetsiz deneme: harf sayısına göre kaba tahmin
        ks = " ".join(s["soz"] for s in SAHNE).split(); c = np.cumsum([0] + [len(k) + 1 for k in ks]) / sum(len(k) + 1 for k in ks) * len(a) / u.HZ
        return list(zip(ks, c[:-1], c[1:]))
    from faster_whisper import WhisperModel
    x = np.interp(np.arange(0, len(a), 1.5), np.arange(len(a)), a).astype(np.float32)
    metin = " ".join(s["soz"] for s in SAHNE)
    bol = WhisperModel("medium", device="cpu", compute_type="int8").transcribe(x, language="tr", beam_size=5, word_timestamps=True, initial_prompt=metin)[0]
    return [(w.word, w.start, w.end) for b in bol for w in b.words]


def okuma_hazirla(yol):
    """Tek parça okunan sesi sahnelere böler; kelime anlarını ve ağız hareketini çıkarır."""
    import scipy.io.wavfile, warnings
    warnings.simplefilter("ignore"); hz, a = scipy.io.wavfile.read(yol); assert hz == u.HZ
    a = a.astype(np.float32); a = sus_kisalt(a / np.abs(a).max() * .9, .2)
    duy = dinle(a); print("  duyulan:", " ".join(k.strip() for k, _, _ in duy), flush=True)
    harf, an = "", []
    for k, b, z in duy:
        k = sade(k.replace("2-3", "iki üç")).replace(" ", "")
        an += [b + (z - b) * j / len(k) for j in range(len(k))]; harf += k
    ks = [(i, k) for i, s in enumerate(SAHNE) for k in s["soz"].split()]; tum = "".join(sade(k) for _, k in ks)
    es = difflib.SequenceMatcher(None, tum, harf, autojunk=False); oran = es.ratio(); print(f"  eşleşme {oran:.3f}")
    assert oran > .9, "ses metinle uyuşmuyor"
    x, y = zip(*[(m.a + j, an[m.b + j]) for m in es.get_matching_blocks() for j in range(m.size)])
    say, kel = 0, []
    for i, k in ks:
        n = len(sade(k)); kel.append([i, k, float(np.interp(say, x, y)), 0]); say += n
    for j, k in enumerate(kel): k[3] = kel[j + 1][2] if j + 1 < len(kel) else len(a) / u.HZ
    n = int(.01 * u.HZ); guc = np.array([np.sqrt((a[j:j + n] ** 2).mean()) for j in range(0, len(a) - n, n)]); yum = np.convolve(guc, np.ones(5) / 5, "same")
    kes = [0]
    for i in range(1, len(SAHNE)):  # sahne arası: kelime sınırının çevresindeki en sessiz an
        b = int(next(k[2] for k in kel if k[0] == i) * 100); l = max(0, b - 35); kes.append((l + int(yum[l:b + 12].argmin())) * n)
    kes.append(len(a)); out = {}; KELIME.clear(); AGIZ.clear()
    for i, s in enumerate(SAHNE):
        p = a[kes[i]:kes[i + 1]]; v = np.flatnonzero(np.abs(p) > .015); b = max(0, v[0] - 480); p = p[b:v[-1] + 960].copy()
        f = min(240, len(p) // 2); p[:f] *= np.linspace(0, 1, f); p[-f:] *= np.linspace(1, 0, f)
        o = (kes[i] + b) / u.HZ; son = len(p) / u.HZ
        KELIME.append([(k, min(max(0, c - o), son), min(max(.05, d - o), son)) for j, k, c, d in kel if j == i])
        m = u.HZ // u.FPS; g = np.array([np.sqrt((p[j:j + m] ** 2).mean()) for j in range(0, len(p), m)]); g /= np.percentile(g, 92)
        AGIZ.append(np.digitize(g, (.16, .45, .8))); out[s["soz"]] = p
        print(f"  sahne {i + 1}: {son:.2f} sn", [(k, round(c, 2)) for k, c, _ in KELIME[-1]])
    return out


def okuma_adi(slug, ic):
    """Metin değişince ad da değişir, böylece eski ses kullanılmaz."""
    return f"{slug}-{hashlib.sha1(' '.join(s['soz'] for s in ic['sahneler']).encode()).hexdigest()[:8]}.okuma.wav"


PARCA = {}
u.seslendir = lambda metin, *_: PARCA[metin]

if __name__ == "__main__":
    for y in sorted((KOK / "icerik").glob("*.json")):
        if sys.argv[1:] and y.stem not in sys.argv[1:]: continue
        ic = json.loads(y.read_text(encoding="utf-8"))
        SAHNE[:] = ic["sahneler"]; SURE.clear(); ZAMAN.clear(); IKINCI.clear(); PARCA.update(okuma_hazirla(KOK / "cikti" / okuma_adi(y.stem, ic))); SIRADAKI[0] = ic.get("siradaki", ""); _sayac[:] = [0, 0]
        u.uret(y)
