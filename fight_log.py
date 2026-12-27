"""Скачать полный лог одного боя с Warcraft Logs в data/logs/<код>_<бой>/.
Запуск: python fight_log.py "https://forever.warcraftlogs.com/reports/КОД?fight=58"
  meta.json    - бой, актёры, способности, playerDetails, таблицы урона/лечения/смертей
  events.jsonl - все события боя, по одному на строку
Страницы кэшируются в pages/, повторный запуск продолжает с места остановки.
"""
import json, re, sys
import probe
from common import HERE, jload, jsave

RESERVE = 100  # столько очков часа не трогаем

META_Q = """query($c:String!,$f:[Int]!){ rateLimitData { limitPerHour pointsSpentThisHour pointsResetIn }
  reportData { report(code:$c) { code title startTime endTime zone { id name } region { slug }
    fights(fightIDs:$f) { id encounterID name kill difficulty size startTime endTime
      bossPercentage fightPercentage averageItemLevel lastPhase friendlyPlayers
      enemyNPCs { id gameID instanceCount } friendlyPets { id gameID petOwner } }
    masterData { gameVersion logVersion actors { id gameID name type subType petOwner server icon }
      abilities { gameID name type icon } }
    playerDetails(fightIDs:$f, includeCombatantInfo:true)
    damage: table(fightIDs:$f, dataType:DamageDone)
    healing: table(fightIDs:$f, dataType:Healing)
    deaths: table(fightIDs:$f, dataType:Deaths) } } }"""

EVENTS_Q = """query($c:String!,$f:[Int]!,$s:Float!,$e:Float!){
  rateLimitData { limitPerHour pointsSpentThisHour pointsResetIn }
  reportData { report(code:$c) { events(fightIDs:$f, startTime:$s, endTime:$e, dataType:All,
    limit:10000, includeResources:true) { data nextPageTimestamp } } } }"""


def ask(tok, q, v):
    r = probe.gql(tok, q, v)
    if r.get("errors"): sys.exit(f"Ошибка API: {r['errors']}")
    rl = r["data"]["rateLimitData"]
    rep = r["data"]["reportData"]["report"]
    if not rep: sys.exit("Отчёт не найден или приватный")
    return rep, rl


def main():
    m = re.search(r"reports/(?:a:)?(\w+).*?fight=(\d+)", sys.argv[1] if len(sys.argv) > 1 else "")
    if not m: sys.exit(__doc__)
    download(m[1], int(m[2]))


def download(code, fid):
    out = HERE / "data" / "logs" / f"{code}_{fid}"
    pages = out / "pages"; pages.mkdir(parents=True, exist_ok=True)
    tok = probe.token(*probe.load_env())

    mf = out / "meta.json"
    if mf.exists(): meta = jload(mf)
    else:
        meta, rl = ask(tok, META_Q, {"c": code, "f": [fid]})
        if not meta["fights"]: sys.exit(f"В отчёте нет боя {fid}")
        jsave(mf, meta); print("очки:", rl)
    ft = meta["fights"][0]
    print(f"{ft['name']} kill={ft['kill']} {(ft['endTime'] - ft['startTime']) / 1000:.0f} с, игроков {len(ft['friendlyPlayers'])}")

    start, n, total = ft["startTime"], 0, 0
    with (out / "events.jsonl.part").open("w", encoding="utf-8") as fo:
        while start is not None:
            pf = pages / f"{n:04d}.json"
            if pf.exists(): pg = jload(pf)
            else:
                rep, rl = ask(tok, EVENTS_Q, {"c": code, "f": [fid], "s": start, "e": ft["endTime"]})
                pg = rep["events"]; jsave(pf, pg)
                print(f"стр. {n}: {len(pg['data'])} событий, очки {rl['pointsSpentThisHour']}/{rl['limitPerHour']}")
                if pg["nextPageTimestamp"] and rl["limitPerHour"] - rl["pointsSpentThisHour"] < RESERVE:
                    sys.exit(f"Лимит почти исчерпан, запусти снова через {rl['pointsResetIn']} с")
            for ev in pg["data"]: fo.write(json.dumps(ev, ensure_ascii=False) + "\n")
            total += len(pg["data"]); start = pg["nextPageTimestamp"]; n += 1
    (out / "events.jsonl.part").replace(out / "events.jsonl")
    print(f"готово: {total} событий -> {out}")


if __name__ == "__main__":
    main()
