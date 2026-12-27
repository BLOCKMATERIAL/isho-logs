"""people.html: кто где проседает и что подтянуть. Собирается вместе с build_all.py."""
from collections import Counter
from statistics import median
import build_compare as C, compare_data as CD, evening, people
from common import CACHE, jload, jsave
from build_compare import CC, esc, mmss, page, pct, table, td, tn

ENCH = {0: "шлем", 1: "шея", 4: "грудь", 6: "ноги", 7: "ступни", 8: "запястья", 9: "кисти рук", 14: "спина", 15: "оружие"}
STAR = CD.STAR   # держали Lady Starsong на Council, этот бой не оцениваем
MELEE = {"Fury", "Arms", "Subtlety", "Retribution", "Enhancement", "Feral"}
MANA = {"Mage", "Priest", "Warlock", "Shaman", "Hunter", "Paladin", "Druid"}
short = {"bandalar": "Bandalar", "gloomlurker": "Gloom-lurker", "gharalis": "Gharalis", "kathris": "Kathris", "ancient": "Ancient", "battalion": "Battalion", "sylvestris": "Sylvestris", "anara": "Anara", "minderel": "Minderel", "stillwind": "Stillwind", "council": "Council", "nythus": "Nythus"}
nm = {f["slug"]: short.get(f["slug"], f["name"]).replace("-", "") for f in people.KILLS}
MED = "медиана" if len(people.KILLS) > 1 else "процентиль"
bad_death = lambda d: d[1] not in ("Unknown Ability", "Divine Intervention", "?")

DEAD = '<i class="rip" role="img" aria-label="смерть"></i>'


def collect(R):
    A = {}
    for k in "hd":
        for n in {n for r in R.values() if k in r for n in r[k]["P"]}:
            q = {s: r[k]["P"][n] for s, r in R.items() if k in r and n in r[k]["P"]}; role = Counter(p["role"] for p in q.values()).most_common(1)[0][0]
            use = {s: p for s, p in q.items() if p["role"] == role and not (s == "council" and (k, n) in STAR)}
            v = [p["pct"] for p in use.values() if p["pct"] is not None]
            A[k, n] = dict(k=k, n=n, q=q, use=use, role=role, spec=Counter(p["spec"] for p in use.values()).most_common(1)[0][0], cls=next(iter(q.values()))["cls"], med=round(median(v)) if v else None, cpm=median(p["cpm"] for p in use.values()))
    A = {i: a for i, a in A.items() if a["med"] is not None}; ilvl = {k: median(list(a["q"].values())[-1]["ilvl"] for a in A.values() if a["k"] == k) for k in {k for k, _ in A}}
    for a in A.values():  # лишний урон: относительно своей группы (ближний бой / дальний / хилы) в том же бою
        grp = lambda p: "h" if p["role"] == "healers" else "m" if p["spec"] in MELEE else "r"; x = []
        if a["role"] != "tanks":
            for s, p in a["use"].items():
                o = [z["hurt"] for m, z in R[s][a["k"]]["P"].items() if z["role"] != "tanks" and grp(z) == grp(p) and m != a["n"] and not (s == "council" and (a["k"], m) in STAR)]
                if len(o) > 1 and median(o): x.append(p["hurt"] / median(o))
        a["hurt"] = median(x) if x else None; a["raid_ilvl"] = ilvl[a["k"]]
        peers = [b for b in A.values() if (b["cls"], b["spec"]) == (a["cls"], a["spec"]) and b["role"] == a["role"] and b is not a and b["med"] is not None]
        a["peer"] = max(peers, key=lambda b: b["med"], default=None)
    return A


def must(a):
    """Подготовка: то, что закрывается до рейда и не зависит от боя."""
    out, q, ev = [], a["q"], a.get("ev"); last = list(q.values())[-1]
    miss = [t for s, t in ENCH.items() if last["ench"].get(s) is False]
    if miss: out.append(f"<b>Чары, {len(miss)}:</b> " + ", ".join(miss) + ".")
    n, pots = (ev["n"], ev["pot"]) if ev else (len(q), sum(p["pot"] for p in q.values()))
    if n > 1 and (pots == 0 if a["role"] == "tanks" else pots / n < .6):
        out.append(f"<b>Зелья:</b> {pots} за {n} {'пулов' if ev else 'боёв'}. " + ("Брать лечебные и защитные." if a["role"] == "tanks" else "Нужно минимум одно за бой: " + ("боевое." if a["cls"] not in MANA else "боевое или мана." if a["spec"] in MELEE else "мана или руна.")))
    pre = ev["pre"] if ev else [len(p["pre"]) for p in q.values()]; fl = ev["flask"] if ev else any(people.FLASK.search(x) for p in q.values() for x in p["pre"])
    if median(pre) <= 1 and not fl: out.append("<b>Эликсиры:</b> перед боем не больше одного, настоя нет.")
    elif ev and ev["same_role"] and len(pre) > 3 and median(pre[-2:]) <= median(pre[:3]) - 2: out.append(f"<b>Эликсиры:</b> в начале вечера {median(pre[:3]):.0f}, в конце {median(pre[-2:]):.0f}. Обновлять до последнего пула.")
    nf = ev["nofood"] if ev else sum(not p["food"] for p in q.values())
    if nf >= 2: out.append(f"<b>Еда:</b> не было в {nf} {'пулах' if ev else 'боях'} из {n}.")
    if last["ilvl"] < a["raid_ilvl"] - 4: out.append(f'<b>Экипировка:</b> уровень {last["ilvl"]:.0f}, у рейда около {a["raid_ilvl"]:.0f}. Нужны вещи в первую очередь.')
    return out


def advice(a):
    """Игра в бою: процентили, смерти, ошибки на механиках."""
    out, use, m, ev = [], a["use"], a["med"], a.get("ev")
    low = [(s, p) for s, p in use.items() if p["pct"] is not None and p["pct"] < 50 and p["pct"] <= m - 25]
    if low: out.append("<b>Проседает:</b> " + ", ".join(f'{nm[s]} ({p["pct"]}{", смерть на " + mmss(p["dead"][0][0]) if p["dead"] else ""})' for s, p in sorted(low, key=lambda z: z[1]["pct"])[:4]) + ".")
    why = lambda t: esc("удар в ближнем бою" if t == "Melee" else t)
    ds = [(s, d) for s, p in a["q"].items() for d in p["dead"] if bad_death(d)]
    if ds: out.append(f"<b>Смерти, {len(ds)}:</b> " + ", ".join(f"{nm[s]} {mmss(d[0])} ({why(d[1])})" for s, d in ds) + ".")
    if ev and not ev["same_role"]: out.append(f"<b>Смена роли:</b> в бою с убийством {RN[a['role']]}, а начало вечера в другой роли, поэтому процентиль здесь грубый.")
    if ev and len(ev["early"]) >= 2: out.append(f'<b>Ранние смерти, {len(ev["early"])}:</b> ' + ", ".join(f"пул {i} на {mmss(t)}" + (f" ({why(w)})" if w not in ("?", "Unknown Ability") else "") for i, t, w in ev["early"]) + ".")
    if ev and ev["blast"]: out.append("<b>Дух взорвался рядом с рейдом:</b> " + ", ".join(f"пул {i} на {mmss(t)}, задело {c}" for i, t, c in ev["blast"]) + ". С Fixate уводить духа от группы.")
    b = a["peer"]
    if b and m is not None and b["med"] - m >= 15:
        t = f'<b>У кого учиться:</b> {esc(b["n"])}, та же специализация, {MED} {b["med"]}.'
        if a["cpm"] < b["cpm"] * .85 and a["role"] == "dps": t += f' Применений в минуту {a["cpm"]:.0f} против {b["cpm"]:.0f}: меньше простоев.'
        out.append(t)
    if a["hurt"] and a["hurt"] >= 1.35: out.append(f'<b>Лишний урон:</b> получает в {a["hurt"]:.1f} раза больше способностей боссов, чем соседи по роли.'.replace(".", ",", 1))
    return out


def closed(A):
    """Чары, которых не было в прошлом рейде и которые теперь есть. Пробелы этой даты сохраняются для следующей."""
    f = lambda d: CACHE / f"ench_{d}.json"; now = {f"{k}|{n}": [s for s in ENCH if list(a["q"].values())[-1]["ench"].get(s) is False] for (k, n), a in A.items()}; jsave(f(CD.DATE), now)
    i = CD.RAIDS.index(CD.DATE); old = jload(f(CD.RAIDS[i - 1])) if i and f(CD.RAIDS[i - 1]).exists() else {}
    for (k, n), a in A.items():
        l = list(a["q"].values())[-1]["ench"]; a["done"] = [ENCH[s] for s in old.get(f"{k}|{n}", []) if l.get(s)]


def common(A, k, ev=None):
    """Что закрыть всему рейду."""
    g = [a for a in A.values() if a["k"] == k]; sl = Counter(t for a in g for s, t in ENCH.items() if list(a["q"].values())[-1]["ench"].get(s) is False); bad = sum(any(list(a["q"].values())[-1]["ench"].get(s) is False for s in ENCH) for a in g)
    out = [f"<b>Чары:</b> пробелы у {bad} из {len(g)} игроков, слотов без чар: {sum(sl.values())}. Чаще всего: " + ", ".join(f"{t} ({c})" for t, c in sl.most_common(4)) + "."] if sl else []
    if ev:
        t = ev["tot"]; out += [f"<b>Лечебные зелья и камни здоровья:</b> {t['heal']} на весь рейд за {t['n']} пулов. Камень здоровья брать у чернокнижника перед каждым пулом и жать ниже половины здоровья.",
            f"<b>Chain Lightning:</b> {t['chain']} смертей за вечер. С каждым прыжком она бьёт примерно на треть сильнее. Держать 12 метров друг от друга, обоих танков ставить отдельно от ближнего боя.",
            f"<b>Духи:</b> {t['blast']} взрывов задели троих и больше. Игрок с Fixate уходит от группы, остальные сразу убивают духа."]
    return "<ul>" + "".join(f"<li>{x}</li>" for x in out) + "</ul>"


ROLE = {"tanks": 0, "healers": 1, "dps": 2}; RN = {"tanks": "танк", "healers": "хил", "dps": "урон"}
who = lambda a: f'<img class="cls" src="https://wow.zamimg.com/images/wow/icons/medium/class_{a["cls"].lower()}.jpg" alt="{a["cls"]}"><b style="color:{CC[a["cls"]]}">{esc(a["n"])}</b><br><span class="muted">{a["spec"]}, {RN[a["role"]]}</span>'
def level(a): return ("lv1", "Подтянуть срочно") if a["med"] < 35 else ("lv2", "Есть запас") if a["med"] < 65 else ("lv3", "Держит уровень")


def heat(A, k):
    rows = []
    for a in sorted((a for a in A.values() if a["k"] == k), key=lambda a: -a["med"]):
        c = []
        for f in people.KILLS:
            s = f["slug"]; p = a["q"].get(s); off = p and s not in a["use"]
            if not p: c.append('<td class="hc"><span class="muted">—</span></td>'); continue
            note = "держит Lady Starsong, не учитывается" if off and s == "council" and (k, a["n"]) in STAR else f"другая роль: {p['spec']}, не учитывается" if off else ""; dd = [d for d in p["dead"] if d[1] != "Divine Intervention"]
            tip = f'{f["name"]}: {p["pct"]}' + (f'; смерть на {", ".join(mmss(d[0]) for d in dd)}' if dd else "") + (f"; {note}" if note else "")
            c.append(f'<td class="hc{" off" if off else ""}" title="{esc(tip)}">{pct(p["pct"])}{DEAD if dd else ""}</td>')
        rows.append([f'<td class="name">{who(a)}</td>', f'<td class="hc">{pct(a["med"])}</td>', *c])
    return table(["Игрок", "Медиана", *[f'<img class="cls" src="{CD.icon(f)}" alt=""><br>{short.get(f["slug"], esc(f["name"])).replace("-", "&shy;")}' for f in people.KILLS]], rows, "heat")


def todo(A, k):
    rows = []; li = lambda x: "<ul>" + "".join(f"<li>{t}</li>" for t in x) + "</ul>"
    for a, mu in sorted(((a, must(a)) for a in A.values() if a["k"] == k), key=lambda z: (-len(z[1]), z[0]["med"])):
        c, t = level(a); ad = advice(a); done = f'<p class="ok">Закрыто с прошлого рейда: {", ".join(a["done"])}.</p>' if a.get("done") else ""
        rows.append([f'<td class="name">{who(a)}</td>', td(f'<span class="lv {c}">{t}</span><br><span class="muted">{MED} {a["med"]}</span>'), td((li(mu) if mu else '<span class="ok">Подготовка закрыта</span>') + done), td(li(ad) if ad else "Заметных ошибок нет.")])
    return table(["Игрок", "Оценка по WCL", "Обязательно закрыть до рейда", "Подтянуть в бою"], rows, "todo")


def build():
    R = people.load() if people.KILLS else {}; A = collect(R); closed(A); ev = evening.load() if evening.EV else None
    for (k, n), a in A.items():
        if ev and k == evening.EV["side"] and n in ev["P"]: a["ev"] = ev["P"][n]
    if A and len(people.SIDES) == 1:
        k = people.SIDES; w = CD.WHO[k]; ks = ", ".join(esc(f["name"]) for f in people.KILLS)
        page("people.html", "Кому что подтянуть", f'''<section><h2>Кому что подтянуть: {w}</h2><p>По убийству: {ks}. Число — процентиль WCL за этот бой: у дд и танков по урону, у хилов по лечению. Меньше 35 — подтянуть срочно, до 65 — есть запас.</p>
<p class="note">Это один бой, поэтому оценка грубее, чем за целый рейд. Низкий урон бывает из-за роли: танк держит босса, кто-то больше бил духов.</p></section>
<section><h2>Обязательно всему рейду</h2>{common(A, k, ev)}</section>
<section><h2>Обязательно каждому</h2><p>Слева то, что закрывается до рейда: чары, зелья, эликсиры, еда. Справа ошибки в бою{f" за все {ev['tot']['n']} пулов вечера" if ev else ""}. Сверху те, у кого больше незакрытого.</p>{todo(A, k)}<p class="muted">Ранняя смерть — среди первых пяти в пуле. Взрыв духа засчитан тому, за кем дух шёл, и только если задело троих и больше. Чары взяты из экипировки в бою с убийством.</p></section>''', kind="people"); return A
    if {k for k, _ in A} != {"h", "d"}: page("people.html", "Кому что подтянуть", "<section><h2>Кому что подтянуть</h2><p>Для этого рейда пока нет процентилей WCL: нужны боссы, которых убили оба статика. Если убийства были, пересобери страницу позже.</p></section>", kind="people"); return A
    urgent = lambda k: ", ".join(f'{esc(a["n"])} ({a["med"]})' for a in sorted((a for a in A.values() if a["k"] == k and level(a)[0] == "lv1"), key=lambda a: a["med"])) or "никого"
    best = lambda k: ", ".join(f'{esc(a["n"])} ({a["med"]})' for a in sorted((a for a in A.values() if a["k"] == k), key=lambda a: -a["med"])[:4])
    bmed = lambda k, s: round(median(a["use"][s]["pct"] for a in A.values() if a["k"] == k and s in a["use"] and a["use"][s]["pct"] is not None))
    where = lambda k: ", ".join(f"{nm[s]} ({v})" for s, v in sorted(((s, bmed(k, s)) for s in R if any(a["k"] == k and s in a["use"] and a["use"][s]["pct"] is not None for a in A.values())), key=lambda z: z[1])[:3])
    kill = Counter((k, d[1]) for k in "hd" for r in R.values() for p in r[k]["P"].values() for d in p["dead"] if bad_death(d) and d[1] != "Melee")
    top = lambda k: ", ".join(f"{esc(n)} ({c})" for (q, n), c in kill.most_common() if q == k and c > 1) or "повторов нет"
    side = lambda k, c, t: f'<div><h3><i class="sw {c}"></i>{t}</h3><ul><li><b>Подтянуть в первую очередь:</b> {urgent(k)}.</li><li><b>На кого равняться:</b> {best(k)}.</li><li><b>Боссы, где проседает весь рейд</b> (медиана): {where(k)}.</li><li><b>Что убивает чаще всего:</b> {top(k)}.</li></ul></div>'
    body = f'''
<section><h2>Кому что подтянуть</h2><p>По боссам, которых убили оба статика: {len(R)}. Число — процентиль WCL, медиана показывает обычный уровень игрока. Меньше 35 — подтянуть срочно, до 65 — есть запас.</p>
<div class="two">{side("h", "a", "Honoko")}{side("d", "b", "Downfall")}</div></section>
<section><h2>Honoko: кто где проседает</h2>{heat(A, "h")}<p class="muted">{DEAD} — смерть в этом бою. Бледные ячейки не входят в медиану: другая роль или особая задача. Наведи курсор на ячейку, чтобы увидеть детали.</p></section>
<section><h2>Honoko: обязательно закрыть</h2>{common(A, "h")}{todo(A, "h")}</section>
<section><h2>Downfall: кто где проседает</h2>{heat(A, "d")}<p class="muted">{DEAD} — смерть в этом бою. Бледные ячейки не входят в медиану.</p></section>
<section><h2>Downfall: обязательно закрыть</h2>{common(A, "d")}{todo(A, "d")}</section>
<section><h2>Как читать</h2><ul><li>У дд и танков процентиль считается по урону, у хилов по лечению. Низкий урон танка не значит, что он плохо держит босса, а лечение хила зависит от того, сколько урона получает рейд.</li>
<li>Лишний урон считается без ударов в ближнем бою и сравнивается внутри группы: ближний бой, дальний бой, хилы. Часть этого урона может быть заданием рейда.</li><li>Чары взяты из экипировки в последнем бою. Для колец, пояса, плеч и аксессуаров чары не проверяются.</li><li>Ротация здесь не разбирается: таблица показывает, где искать причину.</li></ul></section>'''
    page("people.html", "Кому что подтянуть", body, kind="people"); return A

