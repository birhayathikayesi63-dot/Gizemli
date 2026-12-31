"""Yalnızca GitHub Actions içinde çalışır.
Videolar "videolar" dalında tek kayıt olarak durur (depo şişmesin); kontrol sayfaları bu dala yazılır."""
import json, os, pathlib, shutil, subprocess, time


def git(*k, env=None, kontrol=True):
    r = subprocess.run(["git", *map(str, k)], text=True, capture_output=True, env={**os.environ, **(env or {})})
    if kontrol and r.returncode:
        raise SystemExit(f"git {k[0]}: {r.stderr}")
    return r.stdout.strip() if kontrol else r


def dala_yaz(yollar, mesaj):
    dal = os.environ["GITHUB_REF_NAME"]
    git("add", *yollar)
    if git("diff", "--cached", "--quiet", kontrol=False).returncode == 0:
        return
    git("commit", "-qm", mesaj)
    for _ in range(4):
        git("pull", "-q", "--rebase", "origin", dal)
        if git("push", "-q", "origin", f"HEAD:{dal}", kontrol=False).returncode == 0:
            return
        time.sleep(5)
    raise SystemExit("kayıt gönderilemedi")


def kimlik():
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")


if __name__ == "__main__":
    kimlik()
    pathlib.Path("kontrol").mkdir(exist_ok=True)
    pathlib.Path("fotograf").mkdir(exist_ok=True)
    pathlib.Path("kontrol/.gitkeep").touch(); pathlib.Path("fotograf/.gitkeep").touch()
    yeni = sorted(pathlib.Path("cikti").glob("*.mp4"))
    if yeni:
        t = pathlib.Path(os.environ["RUNNER_TEMP"]) / "videolar"
        t.mkdir()
        if git("fetch", "-q", "--depth=1", "origin", "videolar", kontrol=False).returncode == 0:
            for ad in git("ls-tree", "--name-only", "FETCH_HEAD").splitlines():
                with open(t / ad, "wb") as f:
                    subprocess.run(["git", "show", f"FETCH_HEAD:{ad}"], stdout=f, check=True)
        for v in yeni:
            shutil.copy(v, t)
        d = pathlib.Path("durum.json")
        yay = json.loads(d.read_text(encoding="utf-8")) if d.exists() else {}
        tut = {json.loads(f.read_text(encoding="utf-8"))["video"] for f in pathlib.Path("kontrol").glob("*.json")
               if yay.get(f.stem, {}).get("durum") != "yayinda"}
        e = {"GIT_INDEX_FILE": str(t.parent / "video-index")}
        for v in t.glob("*.mp4"):
            if v.name in tut:
                git("update-index", "--add", "--cacheinfo", "100644," + git("hash-object", "-w", v) + "," + v.name, env=e)
        c = git("commit-tree", git("write-tree", env=e), "-m", "Hazir videolar")
        git("push", "-q", "-f", "origin", f"{c}:refs/heads/videolar")
    dala_yaz(["kontrol", "fotograf"], "Kontrol sayfalari")
