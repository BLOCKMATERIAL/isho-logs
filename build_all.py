"""Собрать все страницы сравнения: docs/<дата>/. Запускается из build_site.py.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import build_compare as C, compare_data as CD
from build_compare import *

SKIP = {"Melee", "Shadow Word: Death", "Falling", "Dark Rune", ""}
NOTCAST = {"Auto Shot", "Melee", "Emerald Weakness", "Astral Weakness", "Unstable Dream", "Assimilation", "Boiling Water", "Aspect of the Hawk", "Aspect of the Cheetah", "Trueshot Aura"}
CONS = re.compile(r"Elixir|Flask|Distilled Wisdom|^Well Fed$|Rumsey|Firewater|Juju|Potion|Fishliver")
DRINK = {"Restore Mana": ("item", 13444), "Dark Rune": ("spell", 27869), "Major Frenzy Potion": ("spell", 1251940), "Goblin Sapper Charge": ("spell", 13241), "Dense Dynamite": ("spell", None), "Healing Potion": ("spell", None)}
ul = lambda a: "<ul>" + "".join(f"<li>{esc(t)}</li>" for t in a) + "</ul>"


def hp_line(x, names):
    cur, pts, seen = {n: 100.0 for n in names}, [[0, 100]], 0
    for e in x.dmg:
        n = x.n(e["targetID"])
        if n in cur and e.get("maxHitPoints") and e.get("resourceActor") == 2:
            cur[n] = e["hitPoints"] / e["maxHitPoints"] * 100
            if x.T(e) - seen >= 2: seen = x.T(e); pts.append([round(seen, 1), round(sum(cur.values()) / len(cur), 2)])
    return pts + [[round(x.dur, 1), 0 if x.f["kill"] else pts[-1][1]]]


def ov(x): return (x.rank["dps"]["data"] or [None])[0]
def ndeaths(x): return sum(e["type"] == "death" and e["targetID"] in x.P and not e.get("feign") for e in x.E)
def roles(x): c = Counter(p["role"] for p in x.info.values()); return f"{c['tanks']} / {c['healers']} / {len(x.P) - c['tanks'] - c['healers']}"


def hits(x):
    """Урон способностей врагов по рейду: имя -> [урон, Counter(id)]"""
    r = {}
    for e in x.E:
        if e["type"] == "damage" and e.get("targetID") in x.P and x.own(e.get("sourceID")) not in x.P and x.a(e["abilityGameID"]) not in SKIP:
            q = r.setdefault(x.a(e["abilityGameID"]), [0, Counter()]); q[0] += x.val(e); q[1][e["abilityGameID"]] += 1
    return r


def pulls():
    """Все попытки вечера из raids/<дата>.json (pulls), если они записаны."""
    if not CD.PULLS: return ""
    rows = [[tn(i), td(p["at"]), tn("убит" if p["left"] is None else f"{p['left']:.1f}%".replace(".", ","), p["left"] is None), tn(p["dur"]), tn(p["dead"], not p["dead"]), tn(p["blast"], not p["blast"]), td(esc(p["why"]))] for i, p in enumerate(CD.PULLS, 1)]
    return f'<section><h2>Путь к убийству</h2>{table(["#Пул", "Начало", "#Осталось", "#Время", "#Смерти", "#Задело Detonate", "Что решило"], rows)}<p class="muted">«Задело Detonate» — сколько раз за пул взрывы духов попали по игрокам. Смерти считаются вместе с повторными после воскрешения.</p></section>'


def raid_page(f):
    H, D = C.H, C.D; kill, by = f["kill"], f.get("by"); per = lambda x, v: num(v / x.dur); less = lambda a, b: (tn(a[0], a[1] < b[1]), tn(b[0], b[1] < a[1])); more = lambda a, b: (tn(a[0], a[1] > b[1]), tn(b[0], b[1] > a[1]))
    pair = lambda fn, show, cmp: cmp((show(fn(H)), fn(H)), (show(fn(D)), fn(D)))
    rows = [[td("Время убийства" if kill else "Длительность боя" if by else "Длительность лучшей попытки"), *(pair(lambda x: x.dur, mmss, less) if kill else (tn(mmss(H.dur)), tn(mmss(D.dur))))]]
    if not kill: rows.append([td("Осталось здоровья у босса"), *pair(lambda x: x.f["fightPercentage"], lambda v: "убит" if v < .1 and by else f"{v:.1f}%", less)])
    w = CD.WIPES.get(f["slug"], (0, 0)); rows += [[td("Вайпов до убийства" if kill else "Всего попыток"), *less((w[0], w[0]), (w[1], w[1]))] if kill else [td("Неудачных попыток" if by else "Всего попыток"), tn(w[0]), tn(w[1])],
        [td("Состав: танки / хилы / урон"), tn(roles(H)), tn(roles(D))], [td("Средний уровень предметов"), *pair(lambda x: x.f["averageItemLevel"], lambda v: f"{v:.1f}", more)],
        [td("Урон рейда в секунду"), *pair(lambda x: x.total / x.dur, num, more)]]
    if max(H.adds / H.total, D.adds / D.total) > .01: rows += [[td("Урон в секунду по боссам"), *pair(lambda x: (x.total - x.adds) / x.dur, num, more)], [td("Доля урона в другие цели"), *[tn(f"{x.adds / x.total * 100:.0f}%") for x in (H, D)]]]
    rows.append([td("Смерти"), *pair(ndeaths, str, less)])
    if ov(H) and ov(D): rows += [[td(t), *[tn(pct(ov(x)[k]["rankPercent"])) for x in (H, D)]] for t, k in (("WCL: скорость убийства", "speed"), ("WCL: чистота прохождения", "execution"))]
    a, b = hits(H), hits(D); top = sorted({*a, *b}, key=lambda n: -(a.get(n, [0])[0] + b.get(n, [0])[0]))[:8]; mrows = []
    for n in top:
        i = ((a.get(n) or b.get(n))[1]).most_common(1)[0][0]; p, q = a.get(n, [0])[0], b.get(n, [0])[0]; ic = (H.ab.get(i) or D.ab.get(i) or {}).get("icon")
        mrows.append([td(link("spell", i, icon=wh("spell", i).get("i") or ic, sub=n)), f'<td class="what">{esc(wh("spell", i).get("d") or "На Wowhead описания пока нет.")}</td>', tn(num(p), p < q), tn(num(q), q < p)])
    faster = f"{'Honoko' if H.dur < D.dur else 'Downfall'} быстрее на {abs(H.dur - D.dur):.0f} с. " if kill else f"Босса убил только {CD.WHO[by]}. " if by else "Убийства у обоих пока нет, сравниваются лучшие попытки. "
    verdict = f["verdict"] or f"{faster}Смерти: {ndeaths(H)} у Honoko и {ndeaths(D)} у Downfall."
    better = f'''<section><h2>Что улучшить</h2><div class="two"><div><h3><i class="sw a"></i>Honoko</h3>{ul(f["up_h"])}</div><div><h3><i class="sw b"></i>Downfall</h3>{ul(f["up_d"])}</div></div></section>''' if f["up_h"] or f["up_d"] else ""
    hpt = "Здоровье босса" if len(f["hp"]) == 1 else "Здоровье боссов, среднее"
    dt = lambda x: deaths(x) if ndeaths(x) else "<p>Никто не погиб.</p>"
    body = f'''
<section><h2>{esc(f["name"])}: Honoko и Downfall</h2><p>{esc(verdict)}</p>{f'<p class="note">{esc(CD.NOTE)}</p>' if CD.NOTE else ""}
{table(["", '#<i class="sw a"></i>Honoko', '#<i class="sw b"></i>Downfall'], rows)}
<p class="muted">Логи: <a href="{H.url}" target="_blank" rel="noopener">Honoko, бой {f["h"]}</a> · <a href="{D.url}" target="_blank" rel="noopener">Downfall, бой {f["d"]}</a>. Зелёным отмечен лучший показатель.</p></section>{pulls()}
<section><h2>{hpt}</h2>{RL}{chart(hpt + ", %", [dict(name="Honoko", color="#3987e5", pts=hp_line(H, f["hp"])), dict(name="Downfall", color="#d95926", pts=hp_line(D, f["hp"]))])}
<p class="muted">{"Показан " + esc(f["hp"][0]) + "." if len(f["hp"]) == 1 else "Учтены: " + esc(", ".join(f["hp"])) + "."}</p></section>
<section><h2>От чего рейд получал урон</h2>{table(["Способность", "Что делает", "#Honoko", "#Downfall"], mrows)}
<p class="muted">Урон за весь бой по всему рейду. Удары в ближнем бою не показаны. Наведи курсор, чтобы открыть подсказку Wowhead.</p></section>
<section><h2>Урон игроков</h2><p>Плотная часть полосы показывает урон по боссам, бледная — по другим целям. Масштаб полос у рейдов общий.</p>
<div class="two"><div><h3><i class="sw a"></i>Honoko</h3>{roster(H, "a")}</div><div><h3><i class="sw b"></i>Downfall</h3>{roster(D, "b")}</div></div></section>
<section><h2>Смерти</h2><div class="two"><div><h3><i class="sw a"></i>Honoko</h3>{dt(H)}</div><div><h3><i class="sw b"></i>Downfall</h3>{dt(D)}</div></div></section>{better}'''
    page(CD.raid_file(f), f"{f['name']}: Honoko и Downfall", body, f["slug"], "raid")


def hstat(x, i):
    """Короткие показатели охотника для обзора и карточек."""
    t = sum(x.by[i].values()); dead = next((x.T(e) for e in x.E if e["type"] == "death" and e["targetID"] == i and not e.get("feign")), None)
    m = mana(x, i); cs = casts(x, i)
    return dict(dps=t / x.dur, total=t, pct=x.pct["dps"].get(x.n(i)), boss=x.pct["boss"].get(x.n(i)), dead=dead, dry=next((a for a, v in m if v < 8), None), auto=len(cs["Auto Shot"]) / min(dead or x.dur, x.dur) * 60,
                volley=len(cs["Volley"]), trap=len(cs["Explosive Trap"]), multi=len(cs["Multi-Shot"]), manapot=len(cs["Restore Mana"]) + len(cs["Dark Rune"]), life=sum(x.val(e) for e in x.dmg if x.own(e["sourceID"]) == i and x.T(e) <= (dead or 1e9)) / (dead or x.dur))


def hunters_page(f):
    H, D, LU, SW = C.H, C.D, C.LU, C.SW; a, b, ca, cb, s, t = abil(H, LU), abil(D, SW), casts(H, LU), casts(D, SW), hstat(H, LU), hstat(D, SW)
    ids = {}
    for x, i in ((H, LU), (D, SW)):
        for e in x.E:
            if e.get("sourceID") == i and e["type"] in ("cast", "damage"): ids.setdefault(x.a(e["abilityGameID"]), Counter())[e["abilityGameID"]] += 1
    known = {v[1]: k for k, v in SP.items()}
    def ln(n, small=False):
        if n in known: return sp(known[n], small)
        if n in DRINK and DRINK[n][1]: return link(*DRINK[n], small=small, sub=None if small else n)
        i = ids[n].most_common(1)[0][0]; ic = (H.ab.get(i) or D.ab.get(i) or {}).get("icon")
        return link("spell", i, icon=wh("spell", i).get("i") or ic, small=small, sub=None if small else n) if i > 1 else esc(n)
    names = [n for n in sorted({*a, *b}, key=lambda n: -max(a[n][0] / H.dur, b[n][0] / D.dur)) if max(a[n][0] / H.dur, b[n][0] / D.dur) >= 5]
    mx = max(max(a[n][0] / H.dur, b[n][0] / D.dur) for n in names); rows = []
    bars = lambda p, q, m, g: f'<td class="pair"><div class="bar a"><i style="width:{p / m * 100:.1f}%" title="Luna: {g(p)}"></i></div><div class="bar b"><i style="width:{q / m * 100:.1f}%" title="Soul Walker: {g(q)}"></i></div></td>'
    for n in names:
        p, q = a[n][0] / H.dur, b[n][0] / D.dur; rows.append([td(ln(n)), bars(p, q, mx, num), tn(num(p), round(p) > round(q)), tn(num(q), round(q) > round(p)), tn(len(ca[n]) or "—"), tn(len(cb[n]) or "—")])
    rows.append([td("<b>Всего</b>"), td(""), tn(num(s["dps"]), s["dps"] > t["dps"]), tn(num(t["dps"]), t["dps"] > s["dps"]), tn(""), tn("")])
    order = ["Volley", "Explosive Trap", "Multi-Shot", "Serpent Sting", "Aimed Shot", "Arcane Shot", "Sniper Shot", "Rapid Fire", "Elune's Light", "Blackhand's Breadth", "Major Frenzy Potion", "Restore Mana", "Dark Rune", "Goblin Sapper Charge"]
    tr = [(ln(n, True), n) for n in order if ca[n] or cb[n]]
    # цели
    tot, tgt = lambda x, i: sum(x.by[i].values()), []
    npc = {x.n(q["id"]): q["gameID"] for x in (H, D) for q in x.f["enemyNPCs"]}
    ns = sorted({*H.by[LU], *D.by[SW]}, key=lambda n: -(H.by[LU][n] / s["total"] + D.by[SW][n] / t["total"])); sh = lambda x, i, n: x.by[i][n] / tot(x, i) * 100
    ns = [n for n in ns if max(sh(H, LU, n), sh(D, SW, n)) >= .5]; m2 = max(max(sh(H, LU, n), sh(D, SW, n)) for n in ns)
    for n in ns:
        g = npc.get(n); lab = f'<a href="https://www.wowhead.com/forever/ru/npc={g}" data-wowhead="npc={g}&amp;domain=ru.forever" target="_blank" rel="noopener">{esc(n)}</a>' if g else esc(n)
        tgt.append([td(lab), bars(sh(H, LU, n), sh(D, SW, n), m2, lambda v: f"{v:.0f}%"), tn(f"{sh(H, LU, n):.0f}%"), tn(f"{sh(D, SW, n):.0f}%")])
    # расходники
    st = lambda x, i: next(e for e in x.E if e["type"] == "combatantinfo" and e["sourceID"] == i); sa, sb = st(H, LU), st(D, SW); no = '<span class="muted">нет</span>'
    au = [{q["name"]: q for q in e["auras"] if CONS.search(q["name"])} for e in (sa, sb)]; con = []
    for n in sorted({*au[0], *au[1]}, key=lambda n: -((n in au[0]) + (n in au[1]))):
        q = au[0].get(n) or au[1][n]; con.append([td(link("spell", q["ability"], icon=q.get("icon"), sub=n)), td("есть" if n in au[0] else no), td("есть" if n in au[1] else no)])
    cnt = lambda c: f"{c} раз" + ("а" if c in (2, 3, 4) else "") if c else no
    for n in ("Major Frenzy Potion", "Restore Mana", "Dark Rune", "Goblin Sapper Charge", "Dense Dynamite", "Healing Potion"):
        if ca[n] or cb[n]: con.append([td(ln(n)), td(cnt(len(ca[n]))), td(cnt(len(cb[n])))])
    ap = lambda x, i: next((e["attackPower"] for e in x.E if e["type"] == "cast" and e.get("sourceID") == i and e.get("attackPower")), 0)
    cmpr = lambda n, p, q, g=num: [td(n), tn(g(p), p > q), tn(g(q), q > p)]
    dry = lambda v: tn(mmss(v)) if v else tn("не кончилась", True)
    srows = [cmpr("Автоматических выстрелов в минуту", s["auto"], t["auto"], lambda v: f"{v:.1f}".replace(".", ",")), [td("Мана упала ниже 8%"), dry(s["dry"]), dry(t["dry"])]]
    if s["dead"] or t["dead"]: srows += [[td("Время смерти"), *[tn(mmss(q["dead"]) if q["dead"] else "нет") for q in (s, t)]], cmpr("DPS до смерти", s["life"], t["life"])]
    srows += [cmpr("Ловкость", sa["agility"], sb["agility"]), cmpr("Рейтинг крита", sa["critRanged"], sb["critRanged"]), cmpr("Сила атаки в начале боя", ap(H, LU), ap(D, SW))]
    t1, t2, diff = talents(); same = "" if diff else "Таланты полностью совпадают. "
    card = lambda x, i, c, r, q: f'<div class="card" style="--c:{c}"><h3>{player(x, i)}</h3><div class="big">{num(q["dps"])}<small>DPS</small></div><p>' + (f'{pct(q["pct"])} процентиль WCL · {pct(q["boss"])} только по боссам' if q["pct"] is not None else "Процентиля нет: босс не убит") + f'</p><p class="muted">{r} · бой {mmss(x.dur)} · урон {num(q["total"])}</p></div>'
    note = f'<p class="note">{esc(f["hv"])}</p>' if f["hv"] else ""; change = f'<section><h2>Что менять Luna</h2>{ul(f["hl"])}</section>' if f["hl"] else ""
    r2 = "Downfall" if f["d"] else "общий рейд"; r1 = "Honoko" if f["d"] else "общий рейд"
    body = f'''
<section><h2>{esc(f["name"])}: Luna и Soul Walker</h2><div class="vs">{card(H, LU, "var(--a)", r1, s)}<div class="mark">и</div>{card(D, SW, "var(--b)", r2, t)}</div>{note}</section>{change}
<section><h2>Урон по способностям</h2>{HL}{table(["Способность", "DPS", "#Luna", "#Soul Walker", "#Применений Luna", "#Применений Soul"], rows)}<p class="muted">Показаны способности от 5 DPS.</p></section>
<section><h2>Ротация по секундам</h2><p>Каждая метка — одно применение.</p><h3><i class="sw a"></i>Luna Nightwhisper</h3>{timeline(H, LU, "var(--a)", tr)}<h3><i class="sw b"></i>Soul Walker</h3>{timeline(D, SW, "var(--b)", tr)}</section>
<section><h2>В кого стреляли</h2>{HL}{table(["Цель", "Доля урона", "#Luna", "#Soul Walker"], tgt)}</section>
<section><h2>Мана</h2>{HL}{chart("Запас маны, %", [dict(name="Luna", color="#3987e5", pts=mana(H, LU)), dict(name="Soul Walker", color="#d95926", pts=mana(D, SW))])}</section>
<section><h2>Зелья, эликсиры и еда</h2>{table(["Расходник", "Luna", "Soul Walker"], con)}</section>
<section><h2>Показатели и экипировка</h2>{table(["Показатель", "#Luna", "#Soul Walker"], srows)}{gear()}</section>
<section><h2>Таланты</h2><p>{same}{"Отличия обведены оранжевым. " + diff + ". " if diff else ""}Наведи курсор, чтобы прочитать описание.</p><div class="two"><div><h3><i class="sw a"></i>Luna</h3>{t1}</div><div><h3><i class="sw b"></i>Soul Walker</h3>{t2}</div></div></section>'''
    page(CD.hunt_file(f), f"{f['name']}: Luna и Soul Walker", body, f["slug"], "hunters")


def work(slug):
    f = next(q for q in CD.FIGHTS if q["slug"] == slug); C.setup(f)
    if slug == "council" and CD.MANUAL: C.raid(); C.hunters()
    else:
        if f["d"]: raid_page(f)
        if f["hunt"]: hunters_page(f)
    r = lambda x: dict(dur=x.dur, kill=x.f["kill"], left=x.f["fightPercentage"], dps=x.total / x.dur, dead=ndeaths(x), speed=ov(x) and ov(x)["speed"]["rankPercent"], ex=ov(x) and ov(x)["execution"]["rankPercent"])
    return slug, r(C.H), r(C.D), hstat(C.H, C.LU) if f["hunt"] else None, hstat(C.D, C.SW) if f["hunt"] else None, {k: v for k, v in C.WH.items() if "en" in v}  # без устаревших записей кэша


def solo_tiles(R):
    t = lambda v, l: f'<div class="tile"><b>{v}</b><span>{l}</span></div>'; out = ""
    for f in CD.SOLO:
        j = "hd".index(f["by"]); q, o = R[f["slug"]][j], R[f["slug"]][1 - j]; w, z = CD.WHO[f["by"]], CD.WHO["hd"[1 - j]]
        out += t(mmss(q["dur"]), f"{esc(f['name'])}: убийство, {w}") + t(q["dead"], "смертей в бою с убийством") + t(CD.WIPES.get(f["slug"], (0, 0))[j], f"неудачных попыток до убийства, {w}") + t(f"{o['left']:.1f}%".replace(".", ","), f"лучшая попытка, {z}")
    return out


def overview(R):
    boss = lambda f, fl: f'<td><a class="boss" href="{fl(f)}"><img src="{CD.icon(f)}" alt="">{esc(f["name"])}</a></td>'; kills = CD.KILLS
    rr = []
    for f in CD.FIGHTS:
        if not f["d"]: continue
        h, d, *_ = R[f["slug"]]; w = CD.WIPES.get(f["slug"], (0, 0)); k = f["kill"]; T = lambda q: mmss(q["dur"]) if q["kill"] else f"{q['left']:.1f}% HP".replace(".", ","); hw = f["by"] == "h" if f.get("by") else h["dur"] < d["dur"] if k else h["left"] < d["left"]
        rr.append([boss(f, CD.raid_file), tn(T(h), hw), tn(T(d), not hw), tn(num(h["dps"]), h["dps"] > d["dps"]), tn(num(d["dps"]), d["dps"] > h["dps"]), tn(h["dead"], k and h["dead"] < d["dead"]), tn(d["dead"], k and d["dead"] < h["dead"]), tn(w[0]), tn(w[1]), tn(pct(h["speed"])), tn(pct(d["speed"]))])
    hr, dv = [], lambda v: mmss(v) if v else '<span class="muted">хватило</span>'
    for f in CD.HUNT:
        a, b = R[f["slug"]][2:4]; hr.append([boss(f, CD.hunt_file), tn(num(a["dps"]), a["dps"] > b["dps"]), tn(num(b["dps"]), b["dps"] > a["dps"]), tn(pct(a["pct"])), tn(pct(b["pct"])), tn(dv(a["dry"])), tn(dv(b["dry"])), tn(a["manapot"] or "—"), tn(b["manapot"] or "—")])
    fast = sum(R[f["slug"]][0]["dur"] < R[f["slug"]][1]["dur"] for f in kills); dd = [sum(R[f["slug"]][j]["dead"] for f in kills) for j in (0, 1)]; tm = [sum(R[f["slug"]][j]["dur"] for f in kills) for j in (0, 1)]; ww = [sum(v[j] for v in CD.WIPES.values()) for j in (0, 1)]
    hs = [f for f in CD.HUNT if R[f["slug"]][2]["pct"] is not None and R[f["slug"]][3]["pct"] is not None]; med = lambda j: sorted(R[f["slug"]][j]["pct"] for f in hs)[len(hs) // 2] if hs else "—"; wins = sum(R[f["slug"]][2]["pct"] > R[f["slug"]][3]["pct"] for f in hs)
    good = sum(R[f['slug']][2]['pct'] >= 75 for f in hs)
    dryn = [sum(bool(R[f["slug"]][j]["dry"]) for f in CD.HUNT) for j in (2, 3)]; mp = [sum(R[f["slug"]][j]["manapot"] for f in CD.HUNT) for j in (2, 3)]
    print("итоги:", dict(fast=fast, kills=len(kills), deaths=dd, time=[mmss(q) for q in tm], wipes=ww, median=(med(2), med(3)), luna_wins=wins, of=len(hs), dry=dryn, manapots=mp))
    tile = lambda v, t: f'<div class="tile"><b>{v}</b><span>{t}</span></div>'
    body = f'''
<section><h2>Honoko и Downfall: все боссы</h2>
<p>Оба статика убили одни и те же {len(kills)} боссов Hyjal Summit, а The Wild King пока не дался никому. Honoko быстрее на {fast} боссах из {len(kills)}. По смертям и числу попыток статики почти равны.</p>
<div class="tiles">{tile(f"{fast} : {len(kills) - fast}", "кто быстрее убил босса, Honoko : Downfall")}{tile(f"{mmss(tm[0])} / {mmss(tm[1])}", "сумма времени убийств")}{tile(f"{dd[0]} / {dd[1]}", "смертей в боях с убийством")}{tile(f"{ww[0]} / {ww[1]}", "неудачных попыток за вечер")}</div>
{table(["Босс", *["#Honoko", "#Downfall"] * 5], rr, "pairs", ["Время", "DPS рейда", "Смерти", "Вайпы", "Скорость, WCL"])}
<p class="muted">Скорость — процентиль WCL по времени убийства. Для The Wild King взяты лучшие попытки. Onyxia не сравнивается: статики убивали её вместе, в обоих отчётах один и тот же бой.</p></section>
<section><h2>Что видно по рейдам</h2><div class="two"><div><h3><i class="sw a"></i>Honoko</h3>{ul(["Сильнее там, где важна аккуратность: Time-Lost Battalion без смертей, у Downfall их 12.", "Слабее на последних боссах: на Nythus и The Wild King рейд теряет людей и урон.", "Много лишнего урона от способностей, от которых можно уйти: Starfall на Anara, Freezing Trap на Stillwind, Detonate на The Wild King."])}</div>
<div><h3><i class="sw b"></i>Downfall</h3>{ul(["Сильный урон в одну цель: Ancient of Decay за 1:28, скорость 94.", "Ближе к убийству The Wild King: осталось 8,2% против 22,5% у Honoko.", "Просадки случаются резко: 12 смертей на Time-Lost Battalion и 4 одновременные на Stillwind."])}</div></div></section>
<section><h2>Luna Nightwhisper и Soul Walker</h2>
<p>У Luna хороший уровень игры. Серый лог один, на Council of Thorns, а в {good} из {len(hs) - 1} остальных боёв процентиль 75 и выше, то есть фиолетовый. Типичный результат (медиана) — {med(2)} у Luna и {med(3)} у Soul Walker. Luna впереди на {wins} боссах из {len(hs)}.</p>
{table(["Босс", *["#Luna", "#Soul Walker"] * 4], hr, "pairs", ["DPS", "Процентиль WCL", "Мана кончилась", "Мана и руны"])}
<p class="muted">«Мана кончилась» — когда запас впервые упал ниже 8%. «Мана и руны» — сколько раз за бой выпито {MANA(small=True)} или {RUNE(small=True)}. На Nythus Soul Walker погиб на 1:34.</p></section>
<section><h2>Главное для Luna</h2><ol class="todo">
<li><b>Мана.</b> Она кончалась в {dryn[0]} боях из {len(CD.FIGHTS)}, у Soul Walker в {dryn[1]}. При этом за все бои Luna не выпила ни одного зелья маны и ни одной руны, а Soul Walker использовал их {mp[1]} раз. Начать проще всего с {RUNE(small=True)}: Soul Walker совмещает её с {FRENZY(small=True)}.</li>
<li><b>Бои с несколькими целями.</b> {sp("volley")}, {sp("trap")} и {sp("multi")} решают на Council of Thorns, Onyxia и Nythus. Именно там самое большое отставание по процентилям или упущенный урон.</li>
<li><b>Одна цель.</b> Здесь всё хорошо: ротация совпадает с Soul Walker. Остаётся меньше прерывать {sp("auto")} движением, это видно на Ancient of Decay и Stillwind.</li></ol></section>'''
    if not CD.MANUAL:  # новый рейд: только посчитанные числа, без выводов прошлого рейда
        i = body.index("<p>Оба статика"); body = body[:i] + ("<p>" + " ".join(f"{esc(f['name'])}: убил только {CD.WHO[f['by']]}, у второго статика взята лучшая попытка." for f in CD.SOLO) + "</p>" if CD.SOLO and not kills else f"<p>Убиты обоими: {len(kills)}. Без убийства хотя бы у одного: {len(CD.PAIRS) - len(kills)}, там сравниваются лучшие попытки.</p>") + (f'<p class="note">{esc(CD.NOTE)}</p>' if CD.NOTE else "") + body[body.index("</p>", i) + 4:]
        i = body.index('<p class="muted">Скорость — процентиль'); body = body[:i] + '<p class="muted">Скорость — процентиль WCL по времени убийства.</p></section>'
        if CD.SOLO and not kills:  # общих убийств нет: вместо нулей показываем, кто убил
            p = body.index('<div class="tiles">'); e = body.index("</div>\n", p); body = body[:p] + '<div class="tiles">' + solo_tiles(R) + body[e:]
        if hr: body += f'''<section><h2>Luna Nightwhisper и Soul Walker</h2><p>{f"Медиана процентилей: {med(2)} у Luna и {med(3)} у Soul Walker. Luna впереди на {wins} боссах из {len(hs)}. Мана кончалась в {dryn[0]} боях у Luna и в {dryn[1]} у Soul Walker; зелий маны и рун выпито {mp[0]} и {mp[1]}." if hs else "Процентиль WCL даёт только за убийство, поэтому у одного из охотников его нет. Подробный разбор открывается по названию босса."}</p>{table(["Босс", *["#Luna", "#Soul Walker"] * 4], hr, "pairs", ["DPS", "Процентиль WCL", "Мана кончилась", "Мана и руны"])}</section>'''
    cut = body.find("<section><h2>Luna Nightwhisper и Soul Walker</h2>")
    if cut >= 0: page("luna.html", "Luna и Soul Walker", '<section><h2>Гайд</h2><p><a href="../2026-12-26/guide.html"><b>Гайд на The Wild King</b></a>: ротация, бой по времени, что и когда пить.</p><p><a href="../barrow.html"><b>Шпаргалка на Barrow Deeps</b></a>: граф приоритетов и тайминги по каждому боссу.</p></section>' + body[cut:], kind="luna"); body = body[:cut]
    page("all.html", "Honoko и Downfall: все боссы", body)
    jsave(CACHE / f"sum_{CD.DATE}.json", dict(kills=len(kills), fast=fast, time=tm, deaths=dd, wipes=ww, solo=solo_tiles(R) if CD.SOLO and not kills else ""))


if __name__ == "__main__":
    R = {}
    with ProcessPoolExecutor(5) as ex:
        for slug, a, b, c, d, w in ex.map(work, [f["slug"] for f in CD.FIGHTS]): R[slug] = (a, b, c, d); C.WH.update(w)
    for q in (("item", 13444), ("spell", 27869), ("spell", 1251940)): wh(*q)
    overview(R); import build_people, build_guide; build_people.build(); CD.DATE == build_guide.DATE and build_guide.ready() and build_guide.build(); jsave(C.WF, C.WH); print("готово:", len(list(OUT.glob("*.html"))), "страниц")
