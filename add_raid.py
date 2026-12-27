"""Добавить новый рейд: python add_raid.py <ссылка на отчёт Honoko> <ссылка на отчёт Downfall> [дата ГГГГ-ММ-ДД]
Берёт по каждому боссу убийство, а если его нет, лучшую попытку; качает логи и пишет raids/<дата>.json.
Повторный запуск докачивает новое и сохраняет выводы, дописанные руками. Потом: python build_site.py <дата>
"""
import re, sys
from datetime import datetime
import fight_log, probe
from common import HERE, jload, jsave

Q = """query($c:String!){ rateLimitData { limitPerHour pointsSpentThisHour pointsResetIn } reportData { report(code:$c) { startTime
  fights(killType:Encounters) { id encounterID name kill fightPercentage startTime endTime friendlyPlayers gameZone { name } } masterData { actors(type:"Player") { id name } } } } }"""
RQ = """query($c:String!,$f:[Int]!){ rateLimitData { limitPerHour pointsSpentThisHour pointsResetIn } reportData { report(code:$c) {
  dps: rankings(fightIDs:$f, playerMetric:dps) boss: rankings(fightIDs:$f, playerMetric:bossdps) } } }"""
HUNTERS = ("Luna Nightwhisper", "Soul Walker")


def main():
    codes = [m[1] for a in sys.argv[1:3] if (m := re.search(r"reports/(?:a:)?(\w+)", a))]
    if len(codes) != 2: sys.exit(__doc__)
    tok = probe.token(*probe.load_env()); rep = [fight_log.ask(tok, Q, {"c": c})[0] for c in codes]
    date = sys.argv[3] if len(sys.argv) > 3 else f"{datetime.fromtimestamp(rep[0]['startTime'] / 1000):%Y-%m-%d}"
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", date): sys.exit("Дата нужна в виде ГГГГ-ММ-ДД")
    out = HERE / "raids" / f"{date}.json"; old = jload(out) if out.exists() else {}
    if old and old["codes"] != codes: sys.exit(f"{out.name} уже занят другими отчётами {old['codes']}. Укажи другую дату третьим аргументом.")
    known = {f["enc"]: f for p in sorted((HERE / "raids").glob("*.json")) for f in jload(p)["fights"]}  # имена и цели боссов из прошлых рейдов
    by, who = [], [{a["id"]: a["name"] for a in r["masterData"]["actors"]} for r in rep]
    for r in rep:
        g = {}
        for f in r["fights"]: g.setdefault(f["encounterID"], []).append(f)
        by.append(g)
    best = lambda l: next((f for f in l if f["kill"]), None) or min(l, key=lambda f: f["fightPercentage"] if f["fightPercentage"] is not None else 100)
    fights, wipes, zones = [], {}, []
    for enc in by[0]:
        if enc not in by[1]: print("пропуск, нет у Downfall:", by[0][enc][0]["name"]); continue
        a, b = best(by[0][enc]), best(by[1][enc]); names = [{who[j][i] for i in f["friendlyPlayers"]} for j, f in enumerate((a, b))]
        same = abs(rep[0]["startTime"] + a["startTime"] - rep[1]["startTime"] - b["startTime"]) < 30000 and len(names[0] & names[1]) > len(names[0]) / 2
        slug = known[enc]["slug"] if enc in known else re.sub(r"\W+", "-", a["name"].lower()).strip("-"); kill = bool(a["kill"] and b["kill"])
        fights.append(dict(slug=slug, name=a["name"], enc=enc, h=a["id"], d=None if same else b["id"], kill=kill, by=None if same or a["kill"] == b["kill"] else "h" if a["kill"] else "d", hunt=HUNTERS[0] in names[0] and HUNTERS[1] in (names[0] if same else names[1])))
        if not same: wipes[slug] = [sum(not f["kill"] for f in g[enc]) for g in by]; zones.append(a["gameZone"]["name"])
    for enc in by[1]:
        if enc not in by[0]: print("пропуск, нет у Honoko:", by[1][enc][0]["name"])
    if not any(f["d"] for f in fights): sys.exit("Нет боссов, которых пробовали оба статика по отдельности")
    for j, k in enumerate("hd"):
        ids = [f[k] for f in fights if f[k]]
        for i in ids: fight_log.download(codes[j], i)
        need = [f[k] for f in fights if f[k] and next(q for q in rep[j]["fights"] if q["id"] == f[k])["kill"] and not (HERE / "data" / "logs" / f"{codes[j]}_{f[k]}" / "rankings.json").exists()]
        if need:
            r = fight_log.ask(tok, RQ, {"c": codes[j], "f": need})[0]
            for i in need:
                q = {m: {"data": [x for x in r[m]["data"] if x["fightID"] == i]} for m in ("dps", "boss")}
                if q["dps"]["data"]: jsave(HERE / "data" / "logs" / f"{codes[j]}_{i}" / "rankings.json", q)
                else: print("процентилей ещё нет, бой", i, "- запусти позже ещё раз")
    prev = {f["slug"]: f for f in old.get("fights", [])}; txt = dict(verdict="", up_h=[], up_d=[], hv="", hl=[])
    for f in fights:
        m = jload(HERE / "data" / "logs" / f"{codes[0]}_{f['h']}" / "meta.json"); ids = {e["id"] for e in m["fights"][0]["enemyNPCs"]}
        f["bosses"] = [a["name"] for a in m["masterData"]["actors"] if a["id"] in ids and a["subType"] == "Boss"] or [f["name"]]; f["hp"] = f["bosses"]
        if f["enc"] in known: f["bosses"], f["hp"] = known[f["enc"]]["bosses"], known[f["enc"]]["hp"]
        p = prev.get(f["slug"], {}); keep = (p.get("h"), p.get("d")) == (f["h"], f["d"])
        f.update({k: p.get(k, v) if keep else v for k, v in txt.items()})
        if keep: f["bosses"], f["hp"] = p["bosses"], p["hp"]
    jsave(out, dict(date=date, zone=old.get("zone") or max(set(zones), key=zones.count), codes=codes, manual=old.get("manual", False), star=old.get("star", []), note=old.get("note", ""), pulls=old.get("pulls", []), evening=old.get("evening"), wipes=wipes, fights=fights), indent=1)
    print("записано:", out.name, "боссов:", len(fights), "\nдальше: python build_site.py", date)


if __name__ == "__main__":
    main()
