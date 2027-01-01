"""Kanalın sesi: Google (Gemini) Puck. Videonun metnini tek parça okutur: cocuk/ornek/SLUG.wav
Ses varsa yeniden okutmaz. Metin değişirse wav dosyasını sil."""
import base64, json, os, pathlib, sys, urllib.error, urllib.request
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
    ic = json.loads(pathlib.Path(f"cocuk/icerik/{sys.argv[1]}.json").read_text(encoding="utf-8"))
    yol = pathlib.Path("cocuk/ornek") / ic["okuma"]
    if not yol.exists():
        assert ANAHTAR, "GEMINI_API_KEY eksik"
        yol.parent.mkdir(exist_ok=True); yol.write_bytes(oku(" ".join(s["soz"] for s in ic["sahneler"]), "Puck")); print("okundu", yol)
