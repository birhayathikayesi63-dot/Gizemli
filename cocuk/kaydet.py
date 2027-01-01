"""Actions içinde çalışır: yayınlanmamış videoları ve seslerini "cocuk-videolar" dalında tek kayıt olarak tutar (depo şişmesin),
kontrol sayfalarını çalışma dalına yazar."""
import json, os, pathlib, subprocess, sys
KOK = pathlib.Path(__file__).parent; sys.path.insert(0, str(KOK.parent))
from kaydet import dala_yaz, git, kimlik

kimlik(); D = "cocuk-videolar"
durum = json.loads((KOK / "durum.json").read_text(encoding="utf-8")) if (KOK / "durum.json").exists() else {}
tut = {f.stem: json.loads(f.read_text(encoding="utf-8"))["video"] for f in (KOK / "kontrol").glob("*.json") if durum.get(f.stem, {}).get("durum") != "yayinda"}
e = {"GIT_INDEX_FILE": str(pathlib.Path(os.environ["RUNNER_TEMP"]) / "cocuk-index")}
uygun = lambda ad: any(ad == v or (ad.startswith(s + "-") and ad.endswith(".okuma.wav")) for s, v in tut.items())
if git("fetch", "-q", "--depth=1", "origin", D, kontrol=False).returncode == 0:
    for l in git("ls-tree", "FETCH_HEAD").splitlines():
        b, ad = l.split("\t")
        if uygun(ad): git("update-index", "--add", "--cacheinfo", f"100644,{b.split()[2]},{ad}", env=e)
for v in (KOK / "cikti").iterdir():
    if uygun(v.name): git("update-index", "--add", "--cacheinfo", f"100644,{git('hash-object', '-w', v)},{v.name}", env=e)
c = git("commit-tree", git("write-tree", env=e), "-m", "Hazir cocuk videolari")
git("push", "-q", "-f", "origin", f"{c}:refs/heads/{D}")
dala_yaz(["cocuk/kontrol"], "Cocuk kontrol sayfalari")
