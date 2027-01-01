"""Aynı metni üç ayrı Google (Gemini) sesiyle, masal anlatır gibi okutur: cocuk/ornek/ses-N-ad.wav
Ücretsiz katman günde yaklaşık 10 istek verdiği için bütün metin tek istekte okunur."""
import base64, json, os, pathlib, time, urllib.error, urllib.request
ANAHTAR = os.environ.get("GEMINI_API_KEY", "").strip()
STIL = "adorable, childlike cartoon friend with a slight playful lisp, giggly, full of wonder, lively sing-song intonation, never flat"


def oku(metin, ses, stil=STIL):
    g = {"model": "gemini-3.8-flash-tts",
         "input": [{"type": "user_input", "content": [{"type": "text", "text": metin, "annotations": [{"type": "speech_metadata", "style": stil}]}]}],
         "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": ses}]}}
    r = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/interactions", json.dumps(g).encode(),
                               {"x-goog-api-key": ANAHTAR, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=180) as c:
            d = json.load(c)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Gemini {e.code}: {e.read().decode(errors='replace')[:500]}")
    return base64.b64decode([x for s in d["steps"] if s["type"] == "model_output" for x in s["content"] if x["type"] == "audio"][-1]["data"])


if __name__ == "__main__":
    if not ANAHTAR:
        print("::notice::GEMINI_API_KEY henüz eklenmemiş.")
    else:
        ic = json.loads(pathlib.Path("cocuk/icerik/001-flamingo.json").read_text(encoding="utf-8"))
        metin = " ".join(s["soz"] for s in ic["sahneler"])
        k = pathlib.Path("cocuk/ornek"); k.mkdir(exist_ok=True)
        for n, ses in enumerate(("Leda", "Puck", "Sadachbia"), 1):
            (k / f"ses-{n}-{ses}.wav").write_bytes(oku(metin, ses)); print("tamam", ses); time.sleep(25)
