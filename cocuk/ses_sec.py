"""Kanalın sesi: Google (Gemini) Puck. Videonun metnini tek parça okutur: cocuk/cikti/SLUG-METIN.okuma.wav
Aynı metnin sesi cocuk-videolar dalında varsa onu kullanır. Beğenilmeyen sesi yeniletmek için metinde küçük bir değişiklik yap."""
import base64, hashlib, json, os, pathlib, subprocess, sys, time, urllib.error, urllib.request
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
    metin = " ".join(s["soz"] for s in ic["sahneler"])
    yol = pathlib.Path("cocuk/cikti") / f"{sys.argv[1]}-{hashlib.sha1(metin.encode()).hexdigest()[:8]}.okuma.wav"
    yol.parent.mkdir(exist_ok=True)
    subprocess.run(["git", "fetch", "-q", "--depth=1", "origin", "cocuk-videolar"])
    eski = subprocess.run(["git", "show", f"FETCH_HEAD:{yol.name}"], capture_output=True)
    if eski.returncode == 0 and len(eski.stdout) > 10000:
        yol.write_bytes(eski.stdout); print("hazır ses kullanıldı", yol)
    else:
        assert ANAHTAR, "GEMINI_API_KEY eksik"
        yol.write_bytes(oku(metin, "Puck")); print("okundu", yol)
