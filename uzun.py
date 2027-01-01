"""uzun/*.json -> yatay (1920x1080) uzun video. Kullanım: python uzun.py slug
SAHTE=1: internetsiz ve ses modelsiz deneme. Her sahne ayrı çekirdekte çizilir, sonra birleştirilir.
Sahne türleri (tur): foto (varsayılan), uc (dönen 3B nesne), baslik (bölüm kartı), liste (şüpheli listesi),
cubuk (sütun grafik), yazi (büyük yazı/alıntı)."""
import json, math, os, pathlib, subprocess, sys, wave
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
import uret
from uret import HZ, KOK, SAHTE, SARI, BEYAZ, calistir, gorsel_bul, muzik, yazi

W, H, FPS = 1920, 1080, 30
CIKTI = KOK / "cikti-uzun"
KOYU = (9, 11, 18)
KIRMIZI = (226, 74, 60)
GECIS = .3


# ---------- ses ----------
def seslendir(metin, ses, hiz):
    if SAHTE:
        return uret.seslendir(metin, ses, hiz)
    if uret._k is None:
        from kokoro_onnx import Kokoro
        uret._k = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
    a, hz = uret._k.create(metin, voice=ses, speed=hiz, lang="en-gb" if ses.startswith("b") else "en-us")
    assert hz == HZ
    a = np.asarray(a, np.float32).reshape(-1)
    i = np.flatnonzero(np.abs(a) > .01)
    assert len(i), f"Boş ses: {metin}"
    return a[max(0, i[0] - 480): i[-1] + 1440]


# ---------- 3B nesne ----------
F = (1 + 5 ** .5) / 2
KOSE = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
                + [(0, a / F, b * F) for a in (-1, 1) for b in (-1, 1)]
                + [(a / F, b * F, 0) for a in (-1, 1) for b in (-1, 1)]
                + [(b * F, 0, a / F) for a in (-1, 1) for b in (-1, 1)]) / 3 ** .5
NORMAL = np.array([(0, b * F, a) for a in (-1, 1) for b in (-1, 1)] + [(b * F, a, 0) for a in (-1, 1) for b in (-1, 1)]
                  + [(a, 0, b * F) for a in (-1, 1) for b in (-1, 1)]) / (1 + F * F) ** .5
DELIK = [.30, .20, .36, .24, .17, .33, .27, .38, .22, .31, .19, .35]  # her yüzde farklı delik
YUZ = []
for _n in NORMAL:
    _i = np.argsort(-(KOSE @ _n))[:5]
    _m = KOSE[_i].mean(0)
    _u = KOSE[_i[0]] - _m; _u /= np.linalg.norm(_u); _v = np.cross(_n, _u)
    _i = _i[np.argsort(np.arctan2((KOSE[_i] - _m) @ _v, (KOSE[_i] - _m) @ _u))]
    YUZ.append((_i, _m, _u, _v))
ISIK = np.array([-.45, .6, .66]); ISIK /= np.linalg.norm(ISIK)


def top(r, renk):
    b = 2 * r + 2
    y, x = np.mgrid[0:b, 0:b]
    x = (x - r) / r; y = (y - r) / r
    d = x * x + y * y
    z = np.sqrt(np.clip(1 - d, 0, 1))
    l = np.clip(x * ISIK[0] - y * ISIK[1] + z * ISIK[2], 0, 1)
    c = np.array(renk)[None, None] * (.22 + .8 * l)[..., None] + 190 * (l ** 22)[..., None]
    return Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)), Image.fromarray((np.clip((1 - np.sqrt(d)) * r, 0, 1) * 255).astype(np.uint8))


_zemin = None


def zemin():
    global _zemin
    if _zemin is None:
        y, x = np.mgrid[0:H, 0:W]
        d = np.sqrt(((x - W / 2) / W) ** 2 + ((y - H * .45) / H) ** 2)
        k = np.clip(1 - d * 1.55, 0, 1)[..., None]
        g = np.random.default_rng(3).normal(0, 1.2, (H, W, 1))
        _zemin = Image.fromarray(np.clip(np.array([7, 9, 15]) + np.array([40, 44, 62]) * k ** 1.5 + g, 0, 255).astype(np.uint8))
    return _zemin.copy()


def uc_boyut(f, t, cx, cy, R, tel=False, sap=0):
    """Delikli, topuzlu on iki yüzlüyü döndürerek çizer. tel: yalnızca parlak çizgiler."""
    S = 2
    b = int(R * 1.28) * 2
    a, e = t * .55 + .4, .42 + .18 * math.sin(t * .35)
    ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    rx = np.array([[1, 0, 0], [0, math.cos(e), -math.sin(e)], [0, math.sin(e), math.cos(e)]])
    M = rx @ ry
    if sap:  # sap: iki karşılıklı delikten geçen çubuk dikey durur, nesne onun etrafında döner
        n = NORMAL[0]; w = np.cross(n, [1, 0, 0]); w /= np.linalg.norm(w)
        a = t * .8
        ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        e = .36; rx = np.array([[1, 0, 0], [0, math.cos(e), -math.sin(e)], [0, math.sin(e), math.cos(e)]])
        q = .10; rz = np.array([[math.cos(q), -math.sin(q), 0], [math.sin(q), math.cos(q), 0], [0, 0, 1]])
        M = rz @ rx @ ry @ np.stack([np.cross(n, w), n, w])
        b = int(R * 2.1) * 2

    def iz(p):
        p = p @ M.T
        s = 4.2 / (4.2 - p[..., 2])
        return np.stack([b * S / 2 + p[..., 0] * s * R * S, b * S / 2 - p[..., 1] * s * R * S], -1)
    im = Image.new("RGB", (b * S, b * S), (0, 0, 0))
    ma = Image.new("L", im.size, 0)
    d, dm = ImageDraw.Draw(im), ImageDraw.Draw(ma)
    kk, kd = iz(KOSE), (KOSE @ M.T)[:, 2]
    poli = lambda q: [tuple(x) for x in q]
    if tel:
        for i, m, u, v in YUZ:
            q = poli(iz(KOSE[i]))
            d.line(q + q[:2], fill=SARI, width=5 * S); dm.line(q + q[:2], fill=255, width=5 * S)
        for p in kk:
            for x in (d, dm):
                x.ellipse((p[0] - 9 * S, p[1] - 9 * S, p[0] + 9 * S, p[1] + 9 * S), fill=SARI if x is d else 255)
    else:
        te = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        sira = sorted(range(12), key=lambda j: (NORMAL[j] @ M.T)[2])
        topr = int(.085 * R * S)
        tp, tm = top(topr, (176, 128, 70))

        def toplar(on):
            for j in np.argsort(kd):
                if (kd[j] > 0) == on:
                    for hed, kay in ((im, tp), (ma, tm)):
                        xy = (int(kk[j, 0] - topr), int(kk[j, 1] - topr))
                        hed.paste(kay, xy, tm) if hed is im else hed.paste(255, (*xy, xy[0] + tm.width, xy[1] + tm.height), tm)

        def cubuk(z0, z1):
            g = .105
            ek = NORMAL[0]; ust, alt = iz(ek * z1), iz(ek * z0)
            yn = np.array([-(ust - alt)[1], (ust - alt)[0]]); yn /= np.linalg.norm(yn)
            for k in np.linspace(-1, 1, 41):
                c = .35 + .75 * max(0, 1 - (k + .35) ** 2)
                r = tuple(int(min(255, x * c)) for x in (214, 196, 160))
                p = [tuple(alt + yn * k * g * R * S), tuple(ust + yn * k * g * R * S)]
                d.line(p, fill=r, width=int(g * R * S / 10) + 4); dm.line(p, fill=255, width=int(g * R * S / 10) + 4)
        ic_ = .795
        if sap:
            cubuk(-ic_ - 1.9 * sap, -ic_)
        toplar(False)
        ara = False
        for j in sira:
            if sap and not ara and (NORMAL[j] @ M.T)[2] > 0:
                cubuk(-ic_, ic_); ara = True
            i, m, u, v = YUZ[j]
            n = NORMAL[j] @ M.T
            on = (n @ np.array([0, 0, 4.2]) - (m @ M.T) @ n) > 0
            halka = lambda r, ic=0: poli(iz(m * (1 - ic) + r * (np.cos(te)[:, None] * u + np.sin(te)[:, None] * v)))
            q = poli(iz(KOSE[i]))
            l = max(0, float(n @ ISIK)) if on else .25 * max(0, float(-n @ ISIK))
            renk = np.array([150, 104, 54]) if on else np.array([70, 50, 32])
            c = tuple(int(min(255, x)) for x in renk * (.28 + .95 * l) + (70 * l ** 8 if on else 0))
            km = Image.new("L", im.size, 0); dk = ImageDraw.Draw(km)
            dk.polygon(q, fill=255); dk.polygon(halka(DELIK[j]), fill=0)
            if on:  # deliğin iç kalınlığı
                ic = Image.new("L", im.size, 0); di = ImageDraw.Draw(ic)
                di.polygon(halka(DELIK[j]), fill=255); di.polygon(halka(DELIK[j] * .96, .09), fill=0)
                im.paste(tuple(int(x * .45) for x in c), (0, 0), ic); ma.paste(255, (0, 0), ic)
            im.paste(c, (0, 0), km); ma.paste(255, (0, 0), km)
            if on:
                acik = tuple(min(255, int(x * 1.35 + 14)) for x in c); koyu = tuple(int(x * .6) for x in c)
                h = halka(DELIK[j] + .012); d.line(h + h[:2], fill=acik, width=3 * S)
                for z in (.045, .075):
                    if DELIK[j] + z < .46:
                        h = halka(DELIK[j] + z); d.line(h + h[:2], fill=koyu, width=2 * S)
                d.line(q + q[:2], fill=acik, width=3 * S)
        toplar(True)
        if sap:
            cubuk(ic_, ic_ + .28 * sap)
    im, ma = im.resize((b, b), Image.LANCZOS), ma.resize((b, b), Image.LANCZOS)
    f.paste(im, (int(cx - b / 2), int(cy - b / 2)), ma)
    return f


# ---------- fotoğraf ----------
def foto_hazirla(r, s):
    r = ImageOps.autocontrast(r.convert("RGB"), cutoff=.3)
    if s.get("kirp"):  # sol, üst, sağ, alt (0-1)
        a = s["kirp"]
        r = r.crop((int(a[0] * r.width), int(a[1] * r.height), int(a[2] * r.width), int(a[3] * r.height)))
    oran = r.width / r.height
    kart = s.get("mod") == "kart" or (s.get("mod") != "tam" and oran < 1.15)
    if kart:
        z = ImageOps.fit(r, (480, 270)).filter(ImageFilter.GaussianBlur(14)).resize((2080, 1170))
        z = Image.eval(z, lambda v: int(v * .38))
        k = ImageOps.contain(r, (1560, 900), Image.LANCZOS)
        if k.height < 800 and k.width < 1500:
            o = min(1560 / r.width, 900 / r.height); k = r.resize((int(r.width * o), int(r.height * o)), Image.LANCZOS)
        return "kart", z, k
    o = max(2240 / r.width, 1260 / r.height)
    return "tam", r.resize((math.ceil(r.width * o), math.ceil(r.height * o)), Image.LANCZOS), None


def foto_kare(haz, p, i, s):
    mod, b, k = haz
    e = .5 * p + .5 * p * p * (3 - 2 * p)
    yon = 1 if i % 2 else -1
    if mod == "tam":
        olc = 1 + (.13 * e if yon > 0 else .13 * (1 - e))
        vw = min(b.width, b.height * W / H) / olc; vh = vw * H / W
        ox, oy = s.get("odak", [.5, .5])
        x = (b.width - vw) * min(1, max(0, ox + .12 * (e - .5) * yon)); y = (b.height - vh) * min(1, max(0, oy + .10 * (e - .5)))
        return b.transform((W, H), Image.AFFINE, (vw / W, 0, x, 0, vh / H, y), Image.BICUBIC)
    f = b.transform((W, H), Image.AFFINE, (1, 0, 80 + 70 * yon * (e - .5), 0, 1, 45), Image.BILINEAR)
    o = .93 + .07 * (e if yon > 0 else 1 - e)
    kw, kh = k.width * o, k.height * o
    x, y = (W - kw) / 2, 500 - kh / 2
    kk = k.transform((W, H), Image.AFFINE, (1 / o, 0, -x / o, 0, 1 / o, -y / o), Image.BICUBIC)
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rectangle((x + 1, y + 1, x + kw - 2, y + kh - 2), fill=255)
    f.paste(kk, (0, 0), m)
    return f


# ---------- yazılar ----------
def sigdir(d, metin, boy, gen):
    while d.textlength(metin, font=yazi(boy)) > gen and boy > 24:
        boy -= 2
    return yazi(boy)


def satirla(d, metin, f, gen):
    sat, s = [], ""
    for k in metin.split():
        if s and d.textlength(s + " " + k, font=f) > gen:
            sat.append(s); s = k
        else:
            s = (s + " " + k).strip()
    return sat + [s]


def karistir(a, b, k):
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


def grafik(s, q, sure, t):
    """Fotoğrafsız sahneler. q: sahnenin başından geçen süre."""
    f = zemin(); d = ImageDraw.Draw(f); tur = s["tur"]
    k = min(1, q / .45); k = 1 - (1 - k) ** 3
    if tur == "uc":
        yer = s.get("yer", "orta")
        cx = {"orta": W / 2, "sol": 620, "sag": 1300}[yer]
        sap = s.get("sap", 0) and (min(1, max(.02, (q - .8) / 1.2)) if s.get("gir") else 1)
        uc_boyut(f, t, cx, 380 if sap else 475, s.get("R", 370) * (.72 if s.get("sap") else 1) * (1 + .05 * q / sure), s.get("tel", False), sap)
        d = ImageDraw.Draw(f)
        for n, (b, a) in enumerate(s.get("bilgi", [])):
            kk = max(0, min(1, (q - .25 - n * sure / (len(s["bilgi"]) + 1)) / .35))
            x = 1130 if yer == "sol" else 130
            y = 230 + n * 190
            d.text((x - 30 * (1 - kk), y), b, font=sigdir(d, b, 96, 720), fill=karistir((30, 33, 46), SARI, kk), anchor="ls") if kk else 0
            d.text((x - 30 * (1 - kk), y + 62), a, font=sigdir(d, a, 40, 720), fill=karistir((30, 33, 46), BEYAZ, kk), anchor="ls") if kk else 0
    elif tur == "baslik":
        uc_boyut(f, t, W / 2, 500, 430, True)
        f = Image.blend(f, zemin(), .80); d = ImageDraw.Draw(f)
        d.text((W / 2, 400), s["ust"], font=yazi(44), fill=karistir(KOYU, (190, 194, 208), k), anchor="mm")
        d.text((W / 2, 510), s["ana"], font=sigdir(d, s["ana"], int(128 * (.9 + .1 * k)), 1640), fill=karistir(KOYU, SARI, k), anchor="mm")
        g = 260 * k; d.rectangle((W / 2 - g, 610, W / 2 + g, 615), fill=SARI)
    elif tur == "liste":
        d.text((W / 2, 130), s["ust"], font=yazi(58), fill=SARI, anchor="mm")
        for n, (m, durum) in enumerate(s["madde"]):
            y = 250 + n * 118
            yl = s.get("yeni", -1); yl = yl if isinstance(yl, list) else [yl]; yeni = n in yl
            kk = max(0, min(1, (q - .5 - .5 * yl.index(n)) / .5)) if yeni else 1
            on = durum == "x"
            renk = karistir(BEYAZ, (118, 122, 136), kk) if on else BEYAZ
            fo = yazi(58); g = d.textlength(m, font=fo)
            d.text((430, y), m, font=fo, fill=renk, anchor="lm")
            if on:
                d.line((420, y + 2, 420 + (g + 20) * kk, y + 2), fill=KIRMIZI, width=8)
                if kk == 1:
                    for c in ((-22, -22, 22, 22), (-22, 22, 22, -22)):
                        d.line((350 + c[0], y + c[1], 350 + c[2], y + c[3]), fill=KIRMIZI, width=10)
            else:
                d.ellipse((328, y - 22, 372, y + 22), outline=SARI, width=6)
    elif tur == "cubuk":
        d.text((W / 2, 120), s["ust"], font=sigdir(d, s["ust"], 56, 1700), fill=SARI, anchor="mm")
        mx = max(v[1] for v in s["veri"]); ara = min(118, 740 / len(s["veri"]))
        for n, (m, v, *oz) in enumerate(s["veri"]):
            y = 225 + n * ara
            kk = max(0, min(1, (q - .2 - n * .16) / .8)); kk = 1 - (1 - kk) ** 3
            o = s.get("one") is None or n in s["one"]
            d.text((640, y), m, font=yazi(40), fill=BEYAZ if o else (130, 134, 148), anchor="rm")
            d.rectangle((670, y - 27, 670 + max(6, 920 * v / mx * kk), y + 27), fill=SARI if o else (84, 90, 110))
            d.text((690 + 920 * v / mx * kk, y), oz[0] if oz else (f"{v * kk:.0f}" if v == int(v) else f"{v * kk:.1f}") + "%",
                   font=yazi(40), fill=BEYAZ if o else (130, 134, 148), anchor="lm")
    elif tur == "yazi":
        if s.get("nesne", True):
            uc_boyut(f, t, W / 2, 480, 420, True); f = Image.blend(f, zemin(), .86); d = ImageDraw.Draw(f)
        boy = s.get("boy", 110)
        while True:
            fo = yazi(boy); sat = satirla(d, s["ana"], fo, 1560)
            if len(sat) * boy * 1.2 < 560 and max(d.textlength(x, font=fo) for x in sat) <= 1600:
                break
            boy -= 4
        y = 470 - (len(sat) - 1) * boy * .6
        for n, x in enumerate(sat):
            kk = max(0, min(1, (q - n * .18) / .4))
            d.text((W / 2, y + n * boy * 1.2 + 14 * (1 - kk)), x, font=fo, fill=karistir((22, 25, 36), s.get("renk") == "beyaz" and BEYAZ or SARI, kk), anchor="mm")
        if s.get("alt"):
            d.text((W / 2, y + len(sat) * boy * 1.2 + 10), s["alt"], font=sigdir(d, s["alt"], 42, 1600), fill=karistir((22, 25, 36), (200, 204, 216), k), anchor="mm")
    return f


_g = None


def golge():
    global _g
    if _g is None:
        y, x = np.linspace(0, 1, H)[:, None], np.linspace(-1, 1, W)[None, :]
        _g = ((1 - .62 * np.clip((y - .66) / .34, 0, 1)) * (1 - .2 * x ** 2) * 256).astype(np.uint16)[..., None]
    return _g


def altyazi_grup(metin, bas, bit):
    """Uzun videoda satır başına en çok 7 kelime."""
    ks = metin.split()
    a = np.array([len(k) + 1.6 + (4 if k[-1] in ".?!" else 2.5 if k[-1] in ",;:" else 0) for k in ks], float)
    a[-1] -= 4 if ks[-1][-1] in ".?!" else 0
    c = np.concatenate([[0], np.cumsum(a / a.sum())]) * (bit - bas) + bas
    cikti, g = [], []
    for i, k in enumerate(ks):
        g.append(i)
        uz = sum(len(ks[j]) + 1 for j in g)
        kalan = len(ks) - i - 1
        if k[-1] in ".?!" or (k[-1] in ",;:" and uz > 18) or (uz > 34 and kalan > 1) or kalan == 0:
            cikti.append((" ".join(ks[j] for j in g), c[g[0]], c[i + 1])); g = []
    return cikti


def etiket_ciz(f, s, q):
    if s.get("vurgu"):
        d = ImageDraw.Draw(f); k = min(1, q / .2)
        d.text((W / 2, 170), s["vurgu"], font=sigdir(d, s["vurgu"], int(150 * (.75 + .25 * k)), 1700), fill=SARI, stroke_width=9, stroke_fill=(0, 0, 0), anchor="mm")
    if s.get("etiket"):  # fotoğrafın ne olduğunu dürüstçe söyleyen küçük yazı
        d = ImageDraw.Draw(f)
        fo = yazi(28); g = d.textlength(s["etiket"], font=fo)
        d.rectangle((40, 40, 72 + g, 92), fill=(0, 0, 0))
        d.text((56, 66), s["etiket"], font=fo, fill=(225, 227, 234), anchor="lm")


def ciz(g, i, z):
    """i. sahnenin z anındaki altyazısız karesi."""
    q = z - g["bas"]; sure = g["bit"] - g["bas"]
    if "haz" in g:
        f = foto_kare(g["haz"], max(0, min(1, q / sure)), i, g["s"])
        f = Image.fromarray(((np.asarray(f, np.uint16) * golge()) >> 8).astype(np.uint8))
    else:
        f = grafik(g["s"], max(0, q), sure, z)
    etiket_ciz(f, g["s"], max(0, q))
    return f


def hazirla(g):
    if "yol" in g and "haz" not in g:
        g["haz"] = foto_hazirla(Image.open(g["yol"]), g["s"])
    return g


def parca_ciz(a):
    i, g, o, n0, n1, yol = a
    hazirla(g); onc = None
    if o:
        hazirla(o); onc = ciz(o, i - 1, o["bit"] - .001)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p",
                           "-threads", "1", "-video_track_timescale", "15360", str(yol)], stdin=subprocess.PIPE)
    kucuk = None
    for j in range(n0, n1):
        z = j / FPS; q = z - g["bas"]
        f = ciz(g, i, z)
        if onc is not None and q < GECIS:
            f = Image.blend(onc, f, max(0, q / GECIS))
        d = ImageDraw.Draw(f)
        for m, b, e in g["gr"]:
            if b <= z < e + .05:
                d.text((W / 2, 1000), m, font=sigdir(d, m, 54, 1700), fill=BEYAZ, stroke_width=6, stroke_fill=(0, 0, 0), anchor="ms")
                break
        if j == n0 + int((n1 - n0) * .72):
            kucuk = f.resize((480, 270), Image.LANCZOS)
        ff.stdin.write(f.tobytes())
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError(f"ffmpeg hatası, sahne {i + 1}")
    return i, kucuk


def kapak_yap(r, satir):
    r = ImageOps.autocontrast(r.convert("RGB"), cutoff=.3)
    o = 800 / r.height; r = r.resize((int(r.width * o), 800), Image.LANCZOS)
    f = Image.new("RGB", (1280, 720), (0, 0, 0))
    x = 1280 - r.width + int(r.width * .06)
    m = Image.fromarray((np.clip(np.linspace(-.05, 3.2, r.width), 0, 1) * 255).astype(np.uint8)[None].repeat(800, 0))
    f.paste(r, (x, -40), m); d = ImageDraw.Draw(f)
    y = 190
    for n, t in enumerate(satir):
        fo = sigdir(d, t, 76 if n == 0 else 124, 660)
        d.text((48, y), t, font=fo, fill=BEYAZ if n == 0 else SARI, stroke_width=10, stroke_fill=(0, 0, 0), anchor="lm"); y += 150
    return f


def main(slug):
    ic = json.loads((KOK / "uzun" / f"{slug}.json").read_text(encoding="utf-8"))
    (CIKTI / "p").mkdir(parents=True, exist_ok=True)
    SON = ic.get("son_ekran", 12)
    bellek, kul, gor, parca, t, bolum = {}, set(), [], [np.zeros(int(.15 * HZ), np.float32)], .15, []
    eksik = []
    if ic.get("kapak"):
        r, _, _ = gorsel_bul({"dosya": "File:" + ic["kapak"]["dosya"]}, set())
        kapak_yap(r, ic["kapak"]["satir"]).save(CIKTI / "kapak.jpg", quality=92)
    for i, s in enumerate(ic["sahneler"]):
        g = {"s": s}
        if s.get("tur", "foto") == "foto":
            ad = s["dosya"]
            if ad not in bellek:
                try:
                    r, b, _ = gorsel_bul({"dosya": ad if ad.startswith("File:") else "File:" + ad, **({"ara": "x"} if SAHTE else {})}, kul)
                    y = CIKTI / "p" / f"r{len(bellek)}.png"; r.convert("RGB").save(y, compress_level=1)
                    bellek[ad] = (y, b)
                    print(f"  {i+1}. {ad} {r.size} [{b['lisans_ad']}]")
                except (SystemExit, Exception) as e:
                    eksik.append(f"{ad}: {e}"); continue
            g["yol"], g["bilgi"] = bellek[ad]
        gor.append(g)
    if eksik:
        raise SystemExit("Fotoğraf sorunu:\n" + "\n".join(eksik))
    for i, g in enumerate(gor):
        s = g["s"]
        ses = seslendir(s["soz"], ic["ses"], s.get("hiz", ic.get("hiz", 1.0)))
        bos = s.get("bosluk", .3)
        g["bas"] = 0 if i == 0 else t - .12
        g["gr"] = altyazi_grup(s["soz"], t, t + len(ses) / HZ)
        if s.get("bolum"):
            bolum.append((g["bas"], s["bolum"]))
        parca += [ses, np.zeros(int(bos * HZ), np.float32)]
        t += len(ses) / HZ + bos
        g["bit"] = t - .12
    t += SON; gor[-1]["bit"] = t
    parca.append(np.zeros(int(SON * HZ), np.float32))
    x = np.concatenate(parca); n = len(x)
    # bölüm bölüm değişen müzik
    m = np.zeros(n, np.float32)
    sin = [int(b * HZ) for b, _ in bolum] + [n]
    if sin[0]:
        sin = [0] + sin
    for j in range(len(sin) - 1):
        a, b = sin[j], min(n, sin[j + 1] + HZ)
        m[a:b] += muzik(b - a, 100 + j * 7, [])
    m /= max(.01, np.abs(m).max())
    ham = np.clip(x / max(np.abs(x).max(), .01) * .85 + m * ic.get("muzik", .085), -1, 1)
    w = CIKTI / f"{slug}.wav"
    with wave.open(str(w), "wb") as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(HZ); o.writeframes((ham * 32767).astype("<i2").tobytes())
    print(f"Süre: {t/60:.2f} dk, {len(gor)} sahne", flush=True)
    sinir = [round(g["bas"] * FPS) for g in gor] + [round(t * FPS)]
    isler = [(i, g, gor[i - 1] if i else None, sinir[i], sinir[i + 1], CIKTI / "p" / f"s{i:03d}.mp4") for i, g in enumerate(gor)]
    sadece = os.environ.get("SAHNE")
    if sadece:
        isler = [isler[int(k) - 1] for k in sadece.split(",")]
    kucuk = {}
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for i, k in ex.map(parca_ciz, isler):
            kucuk[i] = k
    for p in range(0, len(isler), 24):  # kontrol sayfaları
        grup = isler[p:p + 24]
        ss = Image.new("RGB", (4 * 480, math.ceil(len(grup) / 4) * 300), (20, 20, 20)); d = ImageDraw.Draw(ss)
        for j, a in enumerate(grup):
            ss.paste(kucuk[a[0]], (j % 4 * 480, j // 4 * 300 + 28)); d.text((j % 4 * 480 + 6, j // 4 * 300 + 2), str(a[0] + 1), font=yazi(20), fill=SARI)
        ss.save(CIKTI / f"kontrol-{p // 24 + 1}.jpg", quality=85)
    if sadece:
        return
    li = CIKTI / "p" / "liste.txt"
    li.write_text("".join(f"file '{a[5].name}'\n" for a in isler))
    v = CIKTI / f"{slug}.mp4"
    calistir("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", li, "-i", w, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
             "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", v)
    calistir("ffmpeg", "-y", "-loglevel", "error", "-i", v, "-vf", "scale=1280:720", "-c:v", "libx264", "-preset", "medium", "-crf", "27", "-maxrate", "600k",
             "-bufsize", "1800k", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", CIKTI / f"{slug}-onizleme.mp4")
    err = calistir("ffmpeg", "-hide_banner", "-i", CIKTI / f"{slug}-onizleme.mp4", "-vf", "blackdetect=d=0.4:pix_th=0.03,freezedetect=n=0.0002:d=4", "-af", "ebur128", "-f", "null", "-").stderr
    sorun = [x.strip() for x in err.splitlines() if "black_start" in x or "freeze_start" in x]
    lufs = [x.strip() for x in err.splitlines() if x.strip().startswith("I:")][-1:]
    zaman = lambda q: f"{int(q // 60)}:{int(q % 60):02d}"
    say = [f"{zaman(b)} {a}" for b, a in bolum]
    kred = sorted({f"{b['dosya'].removeprefix('File:')} - {b['yazar'] or 'Unknown'} ({b['lisans_ad']}) {b['sayfa']}" for _, b in bellek.values()})
    rap = {"sure": t, "lufs": lufs, "sorun": sorun, "boyut_mb": round(v.stat().st_size / 1e6, 1), "bolumler": say, "krediler": kred,
           "sahneler": [{"no": i + 1, "bas": round(g["bas"], 2), "soz": g["s"]["soz"]} for i, g in enumerate(gor)]}
    (CIKTI / "rapor.json").write_text(json.dumps(rap, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: rap[k] for k in ("sure", "lufs", "sorun", "boyut_mb", "bolumler")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
