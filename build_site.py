"""Собрать сайт в docs/. python build_site.py (все даты) или python build_site.py 2026-12-26 (одна дата).
Главная страница со списком дат пересобирается всегда."""
import os, subprocess, sys
import compare_data as CD
from common import CACHE, HERE, jload
from build_compare import mmss, shell


def index():
    rows = ""
    for d in reversed(CD.RAIDS):
        r, f = jload(HERE / "raids" / f"{d}.json"), CACHE / f"sum_{d}.json"
        if not f.exists() or not (HERE / "docs" / d / "all.html").exists(): continue
        s = jload(f); n = s["kills"]; t = lambda v, l: f'<div class="tile"><b>{v}</b><span>{l}</span></div>'
        logs = " · ".join(f'<a href="https://forever.warcraftlogs.com/reports/{c}" target="_blank" rel="noopener">лог {w}</a>' for c, w in zip(r["codes"], ("Honoko", "Downfall")))
        tiles = s.get("solo") or ''.join((t(n, "боссов убили оба статика"), t(f"{s['fast']} : {n - s['fast']}", "кто быстрее, Honoko : Downfall"), t(f"{mmss(s['time'][0])} / {mmss(s['time'][1])}", "сумма времени убийств"), t(f"{s['deaths'][0]} / {s['deaths'][1]}", "смертей в боях с убийством")))
        rows += f'''<section><h2><a href="{d}/all.html">{CD.human(d)}</a></h2><p>{r["zone"]}. {logs}{". " + r["note"] if r.get("note") else ""}</p><div class="tiles">{tiles}</div>
<p><a href="{d}/all.html">Все боссы</a> · <a href="{d}/people.html">Кому что подтянуть</a></p></section>'''
    (HERE / "docs" / "index.html").write_text(shell("Honoko и Downfall: рейды по датам", '<nav><a href="index.html" aria-current=page>Все даты</a></nav>', rows, "assets/", next((f"{d}/luna.html" for d in reversed(CD.RAIDS) if (HERE / "docs" / d / "luna.html").exists()), "")), encoding="utf-8")


if __name__ == "__main__":
    for d in sys.argv[1:] or CD.RAIDS:
        print("==", d); subprocess.run([sys.executable, str(HERE / "build_all.py")], env={**os.environ, "WCL_RAID": d, "PYTHONIOENCODING": "utf-8"}, check=True)
    (HERE / "docs" / ".nojekyll").touch(); index(); subprocess.run([sys.executable, str(HERE / "build_barrow.py")], env={**os.environ, "PYTHONIOENCODING": "utf-8"}, check=True); print("сайт готов:", HERE / "docs" / "index.html")
