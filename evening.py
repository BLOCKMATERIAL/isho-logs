"""Все пулы вечера на одном боссе: подготовка и ошибки каждого игрока для people.html.
Включается ключом "evening" в raids/<дата>.json: {"side": "h", "slug": "wildking", "fights": [1, 2, ...]}. Недостающие логи докачивает сам."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import build_compare as C, compare_data as CD, fight_log, people
from common import HERE

EV = CD.RAID.get("evening")
HEAL = ("Healthstone", "Healing Potion")


def pull(i):
    f = next(q for q in CD.FIGHTS if q["slug"] == EV["slug"]); x = C.Log(f"{CD.CODE['hd'.index(EV['side'])]}_{i}", f["bosses"])
    P = {x.n(p): dict(pot=0, heal=0, role=x.info[p]["role"], pre=[], food=False) for p in x.P if p in x.info}; dead, fix, det = [], {}, defaultdict(set)
    for e in x.E:
        a, t, s, ty = x.a(e.get("abilityGameID")), e.get("targetID"), e.get("sourceID"), e["type"]
        if ty == "combatantinfo" and x.n(s) in P:
            au = [q.get("name") or "" for q in e.get("auras", [])]; P[x.n(s)].update(pre=[q for q in au if people.PRE.search(q)], food="Well Fed" in au)
        elif ty == "cast" and x.n(s) in P:
            P[x.n(s)]["pot"] += bool(people.POT.search(a)); P[x.n(s)]["heal"] += any(h in a for h in HEAL)
        elif ty == "death" and x.n(t) in P and not e.get("feign"): dead.append((x.n(t), round(x.T(e)), x.a(e.get("killingAbilityGameID") or e.get("abilityGameID")) or "?"))
        elif ty == "applydebuff" and a == "Fixate": fix[s, e.get("sourceInstance")] = x.n(t)
        elif ty == "damage" and a == "Detonate" and t in x.P: det[fix.get((s, e.get("sourceInstance"))), s, e.get("sourceInstance"), round(x.T(e))].add(x.n(t))
    return dict(P=P, dead=dead, det=[(k[0], k[3], len(v)) for k, v in det.items() if k[0]])


def load():
    if not EV: return None
    code = CD.CODE["hd".index(EV["side"])]
    for i in EV["fights"]:
        if not (HERE / "data" / "logs" / f"{code}_{i}" / "events.jsonl").exists(): fight_log.download(code, i)
    with ProcessPoolExecutor(5) as ex: R = list(ex.map(pull, EV["fights"]))
    out = {}
    for n in {n for r in R for n in r["P"]}:
        q = [r["P"][n] for r in R if n in r["P"]]; last = q[-1]["role"]
        out[n] = dict(n=len(q), pot=sum(p["pot"] for p in q), heal=sum(p["heal"] for p in q), pre=[len(p["pre"]) for p in q], flask=any(people.FLASK.search(a) for p in q for a in p["pre"]), nofood=sum(not p["food"] for p in q), same_role=all(p["role"] == last for p in q),
                      early=[(i, t, a) for i, r in enumerate(R, 1) for m, t, a in r["dead"][:5] if m == n and a != "Divine Intervention"], blast=[(i, t, c) for i, r in enumerate(R, 1) for m, t, c in r["det"] if m == n and c >= 3])
    tot = dict(n=len(R), heal=sum(p["heal"] for p in out.values()), chain=sum(a == "Chain Lightning" for r in R for _, _, a in r["dead"]), blast=sum(c >= 3 for r in R for *_, c in r["det"]))
    return dict(P=out, tot=tot)
