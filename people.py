"""Показатели каждого игрока по боссам, которых убили оба статика: people.html строится из них в build_people.py."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import build_compare as C, compare_data as CD, probe, re
from common import HERE, jload, jsave
KILLS = CD.KILLS or CD.SOLO
SIDES = "hd" if CD.KILLS else "".join(k for k in "hd" if any(f["by"] == k for f in KILLS))  # если общих убийств нет, берём бои того, кто убил
HAVE = [(k, f) for f in KILLS for k in SIDES if CD.KILLS or f["by"] == k]
HPS = HERE / "data" / "cache" / f"hps_{CD.DATE}.json"
PRE = re.compile(r"Elixir|Flask|Distilled Wisdom|Supreme Power|Greater Strength|Arcane Elixir|Firewater|Fire Power|Shadow Power|Juju|Titans|Mageblood|Stout|Phalanx|Arthas|Troll's Blood|Stoneshield|Nature Power|Demon Slaying|Rumsey")
FLASK = re.compile("Flask|Distilled|Titans|Supreme Power")
POT = re.compile(r"Potion|Restore Mana|Dark Rune|Mighty Rage|Spellblasting|Rage of the Farseer|Healthstone")


def hps():
    """Процентили хилов по лечению: один запрос на отчёт, дальше из кэша."""
    old = jload(HPS) if HPS.exists() else {}
    if all(f"{k}{f[k]}" in old for k, f in HAVE): return old
    tok, out = probe.token(*probe.load_env()), {}
    for j, k in enumerate("hd"):
        if k not in SIDES: continue
        r = probe.gql(tok, "query($c:String!,$f:[Int]!){rateLimitData{pointsSpentThisHour} reportData{report(code:$c){hps:rankings(fightIDs:$f,playerMetric:hps)}}}", {"c": CD.CODE[j], "f": [f[k] for q, f in HAVE if q == k]})
        if r.get("errors"): raise SystemExit(r["errors"])
        for x in r["data"]["reportData"]["report"]["hps"]["data"]: out[f"{k}{x['fightID']}"] = {c["name"]: c["rankPercent"] for c in x["roles"]["healers"]["characters"]}
        print(r["data"]["rateLimitData"])
    jsave(HPS, out); return out


def fight(slug):
    f = next(q for q in CD.FIGHTS if q["slug"] == slug); C.setup(f); out = {}
    for k, x in (("h", C.H), ("d", C.D)):
        if not any(q == k and g["slug"] == slug for q, g in HAVE): continue
        P = {}; hurt, dead, pot, casts = Counter(), {}, Counter(), Counter()
        for e in x.E:
            t, s, ty = e.get("targetID"), e.get("sourceID"), e["type"]
            if ty == "damage" and t in x.P and x.own(s) not in x.P and x.a(e["abilityGameID"]) not in ("Melee", ""): hurt[t] += x.val(e)
            elif ty == "death" and t in x.P and not e.get("feign"): dead.setdefault(t, []).append((round(x.T(e)), x.a(e.get("killingAbilityGameID") or e.get("abilityGameID")) or "?"))
            elif ty == "cast" and s in x.P:
                if POT.search(x.a(e["abilityGameID"])): pot[s] += 1
                if x.a(e["abilityGameID"]) not in ("Melee", "Auto Shot", "Shoot"): casts[s] += 1
        aura = {e["sourceID"]: [a.get("name") or "" for a in e.get("auras", [])] for e in x.E if e["type"] == "combatantinfo"}
        for i in x.P:
            p = x.info.get(i)
            if not p: continue
            g = [q for q in (p["combatantInfo"].get("gear") or []) if q.get("id")]; n = x.n(i)
            P[n] = dict(cls=x.A[i]["subType"], role=p["role"], spec=p["specs"][0]["spec"], pct=x.pct["dps"].get(n), dps=round(sum(x.by[i].values()) / x.dur), hurt=round(hurt[i] / x.dur), dead=dead.get(i, []), pot=pot[i], cpm=round(casts[i] / x.dur * 60, 1),
                        pre=[a for a in aura.get(i, []) if PRE.search(a)], food=any("Well Fed" == a for a in aura.get(i, [])), ench={q["slot"]: bool(q.get("permanentEnchant")) for q in g}, ilvl=sum(q["itemLevel"] for q in g if q["slot"] not in (3, 18)) / max(1, sum(q["slot"] not in (3, 18) for q in g)))
        out[k] = dict(P=P, dur=x.dur, fid=f[k])
    return slug, out


def load():
    hp = hps()
    with ProcessPoolExecutor(5) as ex: R = dict(ex.map(fight, [f["slug"] for f in KILLS]))
    for r in R.values():
        for k in r:
            for n, p in r[k]["P"].items():
                if p["role"] == "healers": p["pct"] = hp.get(f"{k}{r[k]['fid']}", {}).get(n)
    return R

