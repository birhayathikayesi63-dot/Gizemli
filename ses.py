"""metinler/*.txt -> sesler/*.wav + *.json (her satirin baslangic/bitis saniyesi).
Sesi zaten olan ve metni degismeyen dosyalari atlar."""
import hashlib, json, pathlib
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

SES, BOSLUK, BAS, SON = "am_michael", 0.34, 0.15, 0.6
cikti = pathlib.Path("sesler")
cikti.mkdir(exist_ok=True)
k = None
for f in sorted(pathlib.Path("metinler").glob("*.txt")):
    metin = f.read_text(encoding="utf-8")
    ozet = hashlib.sha256((SES + metin).encode()).hexdigest()
    wav, js = cikti / f"{f.stem}.wav", cikti / f"{f.stem}.json"
    if wav.exists() and js.exists() and json.loads(js.read_text())["ozet"] == ozet:
        print("Atlandi:", f.stem)
        continue
    k = k or Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
    parca, satirlar, t, hz = [], [], BAS, 24000
    parca.append(np.zeros(int(BAS * hz), np.float32))
    for s in filter(None, map(str.strip, metin.splitlines())):
        a, hz2 = k.create(s, voice=SES, speed=1.0, lang="en-us")
        assert hz2 == hz
        a = np.asarray(a, np.float32).reshape(-1)
        idx = np.flatnonzero(np.abs(a) > 0.01)
        assert len(idx), f"Bos ses: {s}"
        a = a[max(0, idx[0] - 480): idx[-1] + 1440]
        satirlar.append({"metin": s, "bas": round(t, 3), "bit": round(t + len(a) / hz, 3)})
        b = np.zeros(int(BOSLUK * hz), np.float32)
        parca += [a, b]
        t += (len(a) + len(b)) / hz
    parca.append(np.zeros(int(SON * hz), np.float32))
    x = np.concatenate(parca)
    sure = len(x) / hz
    assert 15 < sure < 60, f"Beklenmeyen sure: {sure:.1f} sn"
    sf.write(wav, x, hz)
    js.write_text(json.dumps({"ozet": ozet, "sure": round(sure, 3), "satirlar": satirlar}, indent=1), encoding="utf-8")
    print(f"Tamam: {f.stem} {sure:.1f} sn")
