"""Çocuk kanalı denemesi: ana video motorunu renkli tasarım, küçük karakter ve Türkçe sesle kullanır. Hiçbir yere yayınlamaz."""
import difflib, math, pathlib, re, sys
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
    if mod == "tam":
        return _eski_hazirla(r, mod)
    _sayac[1] += 1
    k = ImageOps.expand(ImageOps.contain(ImageOps.autocontrast(r, cutoff=.3), (980, 900), Image.LANCZOS), 20, (255, 255, 255))
    return "kart", zemin(_sayac[1]), k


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


def kare(haz, p, i):
    f = _eski_kare(haz, p, i)
    _sayac[0] += 1; t = _sayac[0] / u.FPS
    a = int(1.5 + 1.5 * math.sin(t * 17) * math.cos(t * 5.3)) % 3
    k = KAR[(a, t % 3.4 < .14)].rotate(4 * math.sin(t * 2.6), resample=Image.BICUBIC)
    f.paste(k, (60, int(1400 - 16 * abs(math.sin(t * 4.2)))), k)
    return f


u.kare = kare


def kapanis(f, q):
    k = min(1, q / .3)
    f = Image.blend(f, zemin(1).crop((0, 0, u.W, u.H)), k)
    d = ImageDraw.Draw(f)
    if k > .5:
        d.text((u.W / 2, 560), "MERAKLI", font=u.yazi(150), fill=u.BEYAZ, stroke_width=12, stroke_fill=(28, 60, 84), anchor="mm")
        d.text((u.W / 2, 720), "SORULAR", font=u.yazi(150), fill=u.SARI, stroke_width=12, stroke_fill=(28, 60, 84), anchor="mm")
        d.text((u.W / 2, 1500), "Yeni soruda görüşürüz!", font=u.yazi(66), fill=u.BEYAZ, stroke_width=7, stroke_fill=(28, 60, 84), anchor="mm")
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
    y *= np.minimum(1, (n - np.arange(n)) / u.HZ)
    return (y / np.abs(y).max()).astype(np.float32)


u.muzik = muzik

if not u.SAHTE:
    import torch
    _yukle = torch.load
    torch.load = lambda *a, **k: _yukle(*a, **{**k, "map_location": "cpu"})  # kütüphane ekran kartı arıyor
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    from faster_whisper import WhisperModel
    tts, kulak = ChatterboxMultilingualTTS.from_pretrained(device="cpu"), WhisperModel("small", device="cpu", compute_type="int8")
    sade = lambda s: re.sub(r"[^\w ]", "", s.replace("I", "ı").replace("İ", "i").lower())

    def seslendir(metin, ses, hiz):
        """Her cümleyi en çok 3 kez okutur, geri dinleyip metne en yakın olanı seçer."""
        en = (0, None)
        for tohum in (11, 22, 33):
            torch.manual_seed(tohum)
            a = tts.generate(metin, language_id="tr", exaggeration=.6, cfg_weight=.3).squeeze(0).numpy().astype(np.float32)
            assert tts.sr == u.HZ
            i = np.flatnonzero(np.abs(a) > .02); a = a[max(0, i[0] - 480): i[-1] + 1440]
            duy = " ".join(s.text for s in kulak.transcribe(np.interp(np.arange(0, len(a), 1.5), np.arange(len(a)), a).astype(np.float32), language="tr")[0])
            puan = difflib.SequenceMatcher(None, sade(metin), sade(duy)).ratio()
            print(f"  ses {puan:.2f} {len(a)/u.HZ:.1f}sn | {duy.strip()}")
            if puan > en[0]: en = (puan, a)
            if puan > .95: break
        assert en[0] > .75, f"ses anlaşılmadı: {metin}"
        return en[1] / np.abs(en[1]).max() * .8

    u.seslendir = seslendir

if __name__ == "__main__":
    for y in sorted((KOK / "icerik").glob("*.json")):
        u.uret(y)
