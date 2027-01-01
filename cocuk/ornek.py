"""Yedek Türkçe seslerden kısa örnekler (Piper)."""
import pathlib, subprocess, urllib.request
M = "Bu gri kuş, büyüyünce pembe olacak! Sence neden? Güneş mi, yağmur mu, yoksa yemek mi?"
k = pathlib.Path("cocuk/ornek"); k.mkdir(exist_ok=True)
for ad in ("dfki", "fahrettin", "fettah"):
    try:
        for uz in (".onnx", ".onnx.json"):
            urllib.request.urlretrieve(f"https://huggingface.co/rhasspy/piper-voices/resolve/main/tr/tr_TR/{ad}/medium/tr_TR-{ad}-medium{uz}", f"/tmp/{ad}{uz}")
        subprocess.run(["python", "-m", "piper", "-m", f"/tmp/{ad}.onnx", "-f", str(k / f"{ad}.wav")], input=M, text=True, check=True)
    except Exception as e:
        print(ad, "olmadı", e)
