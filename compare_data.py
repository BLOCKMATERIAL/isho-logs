"""Один рейд двух статиков из raids/<дата>.json. Дата берётся из переменной WCL_RAID, иначе последняя.
h/d: номера лучших боёв в отчётах Honoko и Downfall (d = null: общий бой). verdict, up_h, up_d, hv, hl: выводы, их можно дописывать руками."""
import os
from common import HERE, jload

RAIDS = sorted(p.stem for p in (HERE / "raids").glob("*.json"))
DATE = os.environ.get("WCL_RAID") or RAIDS[-1]
RAID = jload(HERE / "raids" / f"{DATE}.json")
MON = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()
def human(d): y, m, q = d[:10].split("-"); return f"{int(q)} {MON[int(m) - 1]} {y}"
CODE, FIGHTS, WIPES, STAR, MANUAL = RAID["codes"], RAID["fights"], RAID["wipes"], {tuple(q) for q in RAID.get("star", [])}, RAID.get("manual", False)
PAIRS = [f for f in FIGHTS if f["d"]]; HUNT = [f for f in FIGHTS if f["hunt"]]; KILLS = [f for f in PAIRS if f["kill"]]
SOLO = [f for f in PAIRS if f.get("by")]  # убил только один статик: by = "h" или "d"
WHO = dict(h="Honoko", d="Downfall"); NOTE, PULLS = RAID.get("note", ""), RAID.get("pulls", [])
raid_file = lambda f: "raid.html" if f["slug"] == "council" else f"raid-{f['slug']}.html"
hunt_file = lambda f: "hunters.html" if f["slug"] == "council" else f"hunters-{f['slug']}.html"
first = lambda l: next((f for f in l if f["slug"] == "council"), l[-1] if l else None)
icon = lambda f: "https://wow.zamimg.com/images/wow/icons/medium/achievement_boss_onyxia.jpg" if f["slug"] == "onyxia" else f"https://assets.rpglogs.com/img/warcraft/bosses/{f['enc']}-icon.jpg"
