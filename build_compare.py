"""Общие части страниц сравнения и подробные страницы Council of Thorns (raid.html, hunters.html).
Запуск: python build_site.py. API WCL не тратит.
Числа считаются из логов; тексты выводов написаны под эту пару боёв.
"""
import hashlib, html, json, re, time, urllib.request
from collections import Counter, defaultdict
from common import CACHE, HERE, jload, jsave
import compare_data as CD

OUT = HERE / "docs" / CD.DATE
VER = hashlib.md5((HERE / "docs" / "assets" / "site.css").read_bytes()).hexdigest()[:8]  # новая версия стилей обходит кэш браузера
REPO = "https://github.com/BLOCKMATERIAL/isho-logs"
esc = lambda s: html.escape(str(s), quote=True)
num = lambda v: f"{v:,.0f}".replace(",", "\u00a0")
mmss = lambda s: f"{round(s) // 60}:{round(s) % 60:02d}"
CC = dict(Warrior="#C69B6D", Paladin="#F48CBA", Hunter="#AAD372", Rogue="#FFF468", Priest="#FFFFFF", Shaman="#4a94ff", Mage="#3FC7EB", Warlock="#a9aaf5", Druid="#FF7C0A")
QC = {1: "#fff", 2: "#1eff00", 3: "#3d95ff", 4: "#c46bff", 5: "#ff8000"}
SLOT = ["Голова", "Шея", "Плечи", "Рубашка", "Грудь", "Пояс", "Ноги", "Ступни", "Запястья", "Кисти рук", "Кольцо 1", "Кольцо 2", "Аксессуар 1", "Аксессуар 2", "Спина", "Правая рука", "Левая рука", "Дальний бой", "Накидка"]
WF = CACHE / "wh_compare.json"
WH = jload(WF) if WF.exists() else {}


def desc(t):
    """Последний абзац class="q" из подсказки Wowhead: текст «что делает»."""
    m = re.findall(r'<div class="q">(.*?)</div>', t, re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<!--.*?-->", "", m[-1])))).strip() if m else ""


def wh(kind, i):
    """Русское имя, иконка и редкость с Wowhead, с локальным кэшем."""
    k = f"{kind}:{i}"
    if k not in WH or (kind == "spell" and "en" not in WH[k]):
        try:
            def get(loc):
                r = urllib.request.Request(f"https://nether.wowhead.com/tooltip/{kind}/{i}?dataEnv=16&locale={loc}", headers={"User-Agent": "Mozilla/5.0"})
                time.sleep(.1); return json.load(urllib.request.urlopen(r, timeout=20))
            j = get(7); en = kind == "spell" and not desc(j.get("tooltip", ""))  # не переведено: берём английский текст
            if en: j = {**j, "tooltip": get(0).get("tooltip", "")}
            WH[k] = {"n": (j.get("name") or "").strip("[]"), "i": j.get("icon"), "q": j.get("quality"), "d": desc(j.get("tooltip", "")), "en": en}
        except Exception as e:
            print("Wowhead:", k, e); return {}
    return WH[k]


class Log:
    def __init__(s, d, bosses):
        p = HERE / "data" / "logs" / d; rk = p / "rankings.json"; s.bosses = set(bosses)
        s.m = jload(p / "meta.json"); s.rank = jload(rk) if rk.exists() else {"dps": {"data": []}, "boss": {"data": []}}
        s.E = [json.loads(l) for l in (p / "events.jsonl").open(encoding="utf-8")]
        s.f = s.m["fights"][0]; s.t0 = s.f["startTime"]; s.dur = (s.f["endTime"] - s.t0) / 1000
        s.A = {a["id"]: a for a in s.m["masterData"]["actors"]}; s.ab = {a["gameID"]: a for a in s.m["masterData"]["abilities"]}
        s.P = set(s.f["friendlyPlayers"]); code, fid = d.split("_"); s.url = f"https://forever.warcraftlogs.com/reports/{code}?fight={fid}"
        s.info = {p["id"]: dict(p, role=r) for r, v in s.m["playerDetails"]["data"]["playerDetails"].items() for p in v}
        s.pct = {k: {c["name"]: c["rankPercent"] for x in s.rank[k]["data"] for r in x["roles"].values() for c in r["characters"]} for k in ("dps", "boss")}
        s.dmg = [e for e in s.E if e["type"] == "damage" and s.own(e.get("sourceID")) in s.P and s.own(e["targetID"]) not in s.P]
        s.by = defaultdict(Counter)
        for e in s.dmg: s.by[s.own(e["sourceID"])][s.n(e["targetID"])] += s.val(e)
        s.total = sum(sum(c.values()) for c in s.by.values()); s.adds = sum(s.off(c) for c in s.by.values())
    def off(s, c): return sum(v for k, v in c.items() if k not in s.bosses)  # урон не по боссам
    def n(s, i): return s.A.get(i, {}).get("name", "?")
    def own(s, i): return s.A.get(i, {}).get("petOwner") or i
    def T(s, e): return (e["timestamp"] - s.t0) / 1000
    def a(s, i): return s.ab.get(i, {}).get("name", "").split(" (Rank")[0]
    def val(s, e): return e["amount"] + e.get("absorbed", 0)
    def id(s, name): return next(i for i in s.P if s.n(i) == name)


def setup(f):
    """Загрузить пару боёв из compare_data; функции ниже работают с H (Honoko) и D (Downfall)."""
    global H, D, LU, SW, XMAX
    H = Log(f"{CD.CODE[0]}_{f['h']}", f["bosses"]); D = Log(f"{CD.CODE[1]}_{f['d']}", f["bosses"]) if f["d"] else H
    LU, SW = (H.id("Luna Nightwhisper"), D.id("Soul Walker")) if f["hunt"] else (None, None); XMAX = max(H.dur, D.dur)


def link(kind, i, name=None, icon=None, small=False, sub=None, color=None, extra=""):
    w = wh(kind, i); ic = (icon or w.get("i") or "inv_misc_questionmark").removesuffix(".jpg").lower()
    nm = name or w.get("n") or f"{kind} {i}"; ru, dom = ("", "forever") if w.get("en") else ("ru/", "ru.forever")
    if sub == nm: sub = None
    return (f'<a class="wh{" sm" if small else ""}" href="https://www.wowhead.com/forever/{ru}{kind}={i}" data-wowhead="{kind}={i}&amp;domain={dom}{extra}" target="_blank" rel="noopener">'
            f'<img src="https://wow.zamimg.com/images/wow/icons/medium/{esc(ic)}.jpg" alt="" loading="lazy"><span{f" style=color:{color}" if color else ""}>{esc(nm)}{f"<small>{esc(sub)}</small>" if sub else ""}</span></a>')


SP = dict(volley=(14295, "Volley"), trap=(14317, "Explosive Trap"), multi=(2643, "Multi-Shot"), sting=(13555, "Serpent Sting"), auto=(75, "Auto Shot"),
          arcane=(14287, "Arcane Shot"), aimed=(20904, "Aimed Shot"), sniper=(1310786, "Sniper Shot"), rapid=(3045, "Rapid Fire"), tranq=(1280634, "Tranquility"),
          fon=(1281765, "Force of Nature"), hurr=(1289129, "Hurricane"), surge=(1280472, "Starsurge"), swarm=(1289133, "Mass Insect Swarm"), taunt2=(14274, "Distracting Shot, ранг 2"), taunt6=(15632, "Distracting Shot, ранг 6"))
sp = lambda k, small=True: link("spell", SP[k][0], sub=None if small else SP[k][1], small=small)
MANA, RUNE = lambda **k: link("item", 13444, **k), lambda **k: link("spell", 27869, **k)
FRENZY = lambda **k: link("spell", 1251940, **k)


def player(x, i):
    c = x.A[i]["subType"]
    return f'<img class="cls" src="https://wow.zamimg.com/images/wow/icons/medium/class_{c.lower()}.jpg" alt="{c}"><b style="color:{CC[c]}">{esc(x.n(i))}</b>'


def pct(v):
    if v is None: return '<span class="muted">нет</span>'
    c = "#b5b5b5" if v < 25 else "#5fdd5a" if v < 50 else "#6db5ff" if v < 75 else "#d197ff" if v < 95 else "#ff9a3c" if v < 99 else "#f083bd"
    return f'<span class="pct" style="--q:{c}">{v}</span>'


def chart(title, series, marks=()):
    d = json.dumps(dict(title=title, xmax=XMAX, series=series, marks=marks), ensure_ascii=False).replace("<", "\\u003c")
    return f'<div class="chart"><script type="application/json">{d}</script></div>'


def table(head, rows, cls="", groups=()):
    """groups: общие заголовки над парами колонок, первая колонка без группы."""
    gr = '<tr class="gr"><th></th>' + "".join(f'<th class="g" colspan="2">{g}</th>' for g in groups) + "</tr>" if groups else ""
    th = "".join(f'<th{" class=num" if h.startswith("#") else ""}>{h.lstrip("#")}</th>' for h in head)
    return f'<div class="wrap"><table class="{cls}"><thead>{gr}<tr>{th}</tr></thead><tbody>{"".join("<tr>" + "".join(r) + "</tr>" for r in rows)}</tbody></table></div>'


td = lambda s: f"<td>{s}</td>"
tn = lambda s, win=False: f'<td class="num{" win" if win else ""}">{s}</td>'
RL = '<div class="legend"><span><i class="sw a"></i>Honoko</span><span><i class="sw b"></i>Downfall</span></div>'
HL = '<div class="legend"><span><i class="sw a"></i>Luna Nightwhisper</span><span><i class="sw b"></i>Soul Walker</span></div>'


def page(fn, title, body, slug=None, kind=None):
    """kind: raid | hunters | people | None (обзор). Меню боссов ведёт на страницы того же вида."""
    cur = next((f for f in CD.FIGHTS if f["slug"] == slug), None); r = cur if cur in CD.PAIRS else CD.first(CD.PAIRS)
    top = [("../index.html", "Все даты", False), ("all.html", "Все боссы", kind is None)]
    if r: top.append((CD.raid_file(r), "Рейды", kind == "raid"))
    top.append(("people.html", "Кому что подтянуть", kind == "people"))
    if kind in ("luna", "hunters", "guide"): top += [("luna.html", "Luna и Soul Walker", kind != "guide"), ("../2026-12-26/guide.html", "Гайд Wild King", kind == "guide"), ("../barrow.html", "Barrow Deeps", False)]  # личный раздел: в меню виден только внутри него
    nav = "".join(f'<a href="{f}"{" aria-current=page" if on else ""}>{t}</a>' for f, t, on in top)
    if kind in ("raid", "hunters"):
        fl, l = (CD.raid_file, CD.PAIRS) if kind == "raid" else (CD.hunt_file, CD.HUNT)
        body = '<nav class="bosses" aria-label="Босс">' + "".join(f'<a href="{fl(f)}"{" aria-current=page" if f["slug"] == slug else ""}><img src="{CD.icon(f)}" alt="">{esc(f["name"])}</a>' for f in l) + "</nav>" + body
    OUT.mkdir(parents=True, exist_ok=True); (OUT / fn).write_text(shell(f"{title}, {CD.human(CD.DATE)}", f'<span class="date">Рейд {CD.human(CD.DATE)}</span><nav>{nav}</nav>', body, "../assets/", "luna.html" if CD.HUNT else ""), encoding="utf-8")


def shell(title, head, body, assets, luna=""):
    mine = f'<a class="mine" href="{luna}">для Luna</a>' if luna else ""
    return f'''<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>{title} | I SHO LOGS</title><link rel="icon" href="data:,"><link rel="stylesheet" href="{assets}site.css?v={VER}">
<script>window.whTooltips = {{ colorLinks: false, iconizeLinks: false, renameLinks: false }};</script>
<script src="https://wow.zamimg.com/js/tooltips.js" defer></script></head>
<body><header><h1><a href="{assets.removesuffix("assets/")}index.html">I SHO LOGS</a></h1>{head}</header><p class="ai" role="note"><b>Это ИИ-анализ наших логов.</b> В цифрах и выводах могут быть ошибки, спорное сверяй с логом на Warcraft Logs.</p><main>{body}</main><footer><span><b>I SHO LOGS</b> · автор <b>Luna</b></span><span>{mine}<a href="{REPO}" target="_blank" rel="noopener">GitHub</a></span></footer><script src="{assets}charts.js"></script></body></html>'''


# ================= рейды =================
def boss_hp(x):
    pts, seen = [], -9
    for e in x.dmg:
        if x.n(e["targetID"]) == "Baelin Ashleaf" and e.get("maxHitPoints") and e.get("resourceActor") == 2 and x.T(e) - seen >= 2:
            seen = x.T(e); pts.append([round(seen, 1), round(e["hitPoints"] / e["maxHitPoints"] * 100, 2)])
    return pts + [[round(x.dur, 1), 0]]


def kicks(x):
    beg = [x.T(e) for e in x.E if e["type"] == "begincast" and x.a(e["abilityGameID"]) == "Tranquility"]
    done = [x.T(e) for e in x.E if e["type"] == "cast" and x.a(e["abilityGameID"]) == "Tranquility" and x.own(e["sourceID"]) not in x.P]
    out = []
    for e in x.E:
        if e["type"] == "interrupt" and x.a(e.get("extraAbilityGameID")) == "Tranquility":
            t = x.T(e); b = max(q for q in beg if q <= t); bad = any(b <= q <= t for q in done)
            out.append(f'<div class="kick{" bad" if bad else ""}"><b>{mmss(b)}</b> {esc(x.n(e["sourceID"]))} · {f"{t - b:.1f}".replace(".", ",")} с{" · опоздали" if bad else ""}</div>')
    return f'<div class="kicks">{"".join(out)}</div>'


def roster(x, cls):
    top = max(sum(c.values()) / l.dur for l in (H, D) for c in l.by.values()); rows = []
    for i, c in sorted(x.by.items(), key=lambda z: -sum(z[1].values())):
        if x.info[i]["role"] == "healers": continue
        t = sum(c.values()); b = t - x.off(c); spec = x.info[i]["specs"][0]["spec"]; w = lambda v: v / x.dur / top * 100
        bar = f'<div class="bar {cls}"><i style="width:{w(b):.1f}%" title="Боссы: {num(b)}"></i><i class="lite" style="width:{w(x.off(c)):.1f}%" title="Другие цели: {num(x.off(c))}"></i></div>'
        rows.append([td(f'{player(x, i)}<br><span class="muted">{spec}{", танк" if x.info[i]["role"] == "tanks" else ""}</span>'), f'<td style="width:32%">{bar}</td>', tn(num(t / x.dur)), tn(num(b / x.dur)), tn(pct(x.pct["dps"].get(x.n(i))))])
    return table(["Игрок", "Урон", "#DPS", "#По боссам", "#WCL"], rows)


def deaths(x):
    rows = []
    for e in x.E:
        if e["type"] == "death" and e["targetID"] in x.P and not e.get("feign"):
            k = e.get("killingAbilityGameID") or e.get("abilityGameID"); a = x.ab.get(k, {})
            how = link("spell", k, small=True, sub=None) if k and k > 1 else "Удар в ближнем бою" if k == 1 else "В логе не указано"
            rows.append([tn(mmss(x.T(e))), td(player(x, e["targetID"])), td(how)])
    return table(["#Время", "Игрок", "Добило"], rows)


def taken(x, nm): return sum(x.val(e) for e in x.E if e["type"] == "damage" and e.get("targetID") in x.P and x.own(e.get("sourceID")) not in x.P and x.a(e["abilityGameID"]) == nm)


def raid():
    ov = lambda x: x.rank["dps"]["data"][0]; he = lambda x: sum(p["role"] == "healers" for p in x.info.values()); ta = lambda x: sum(p["role"] == "tanks" for p in x.info.values())
    boss = lambda x: (x.total - x.adds) / x.dur
    rows = [[td("Время убийства"), tn(mmss(H.dur), 1), tn(mmss(D.dur))],
            [td("Состав: танки / хилы / урон"), *[tn(f"{ta(x)} / {he(x)} / {len(x.P) - ta(x) - he(x)}") for x in (H, D)]],
            [td("Средний уровень предметов"), tn(f"{H.f['averageItemLevel']:.1f}"), tn(f"{D.f['averageItemLevel']:.1f}", 1)],
            [td("Урон рейда в секунду"), tn(num(H.total / H.dur), 1), tn(num(D.total / D.dur))],
            [td("Урон в секунду по боссам"), tn(num(boss(H)), 1), tn(num(boss(D)))],
            [td("Доля урона в Treant"), *[tn(f"{x.adds / x.total * 100:.0f}%") for x in (H, D)]],
            [td("Смерти"), tn(ov(H)["deaths"]), tn(ov(D)["deaths"], 1)],
            [td("WCL: скорость убийства"), *[tn(pct(ov(x)["speed"]["rankPercent"])) for x in (H, D)]],
            [td("WCL: чистота прохождения"), *[tn(pct(ov(x)["execution"]["rankPercent"])) for x in (H, D)]]]
    mech = [("tranq", "Лечит всех боссов и Treant. Обязательно сбивать.", None), ("fon", "Семя, из которого выходят 4 Treant. Главный источник АоЕ-урона.", None),
            ("hurr", "Зона под рейдом. Нужно быстро выйти.", "Hurricane"), ("surge", "Тяжёлый удар Lady Starsong по её танку.", "Starsurge"), ("swarm", "Урон по рейду и промахи. Хилы рассеивают.", "Mass Insect Swarm")]
    mrows = [[td(sp(k, False)), td(t), tn(num(taken(H, n)) if n else "—"), tn(num(taken(D, n)) if n else "—")] for k, t, n in mech]
    body = f'''
<section><h2>Council of Thorns: Honoko и Downfall</h2>
<p>Honoko убили босса на 41 секунду быстрее, но в конце едва не потеряли рейд. Downfall прошли бой медленнее, зато без единой смерти.</p>
{table(["", '#<i class="sw a"></i>Honoko', '#<i class="sw b"></i>Downfall'], rows)}
<p class="muted">Логи: <a href="{H.url}" target="_blank" rel="noopener">Honoko, бой 58</a> · <a href="{D.url}" target="_blank" rel="noopener">Downfall, бой 72</a>. Зелёным отмечен лучший показатель. Процентили WCL со временем меняются.</p></section>
<section><h2>Здоровье боссов</h2>
<p>У четырёх боссов общий запас здоровья. Три босса стоят рядом, поэтому способность, которая задевает всех троих, снимает его втрое быстрее.</p>{RL}
{chart("Здоровье боссов по ходу боя, %", [dict(name="Honoko", color="#3987e5", pts=boss_hp(H)), dict(name="Downfall", color="#d95926", pts=boss_hp(D))], [dict(x=43.8, text="Downfall пропустили Tranquility")])}
<p>На графике видно полку у Downfall около 0:45: боссы восстановили 109 тысяч здоровья, это примерно 15 секунд работы рейда.</p></section>
<section><h2>Прерывания {sp("tranq")}</h2>
<p>Применение длится 1,5 секунды. Рядом с именем указано, через сколько секунд после начала сбили.</p>
<h3><i class="sw a"></i>Honoko: сбили все 13</h3>{kicks(H)}<h3><i class="sw b"></i>Downfall: 14 из 15</h3>{kicks(D)}</section>
<section><h2>Способности боссов</h2>{table(["Способность", "Что делает", "#Урон Honoko", "#Урон Downfall"], mrows)}
<p class="muted">Наведи курсор на способность, чтобы прочитать описание Wowhead. Урон указан за весь бой по всему рейду.</p></section>
<section><h2>Урон игроков</h2><p>Плотная часть полосы — урон по боссам, бледная — по Treant. Масштаб полос у рейдов общий.</p>
<div class="two"><div><h3><i class="sw a"></i>Honoko</h3>{roster(H, "a")}</div><div><h3><i class="sw b"></i>Downfall</h3>{roster(D, "b")}</div></div>
<p class="note">Solo Pack и Downfall Soulreaper весь бой держали Lady Starsong, которая стоит отдельно. Их низкий DPS — следствие этой роли. У Zlaya Nastya WCL учитывает чуть меньше урона: 8 282 засчитаны жрецу.</p></section>
<section><h2>Смерти у Honoko</h2><div class="two"><div>{deaths(H)}</div><div>
<p>На 4:12 погиб Solo Pack, который держал Lady Starsong. Она переключилась на хилов, и на последние полминуты пришлось семь смертей из восьми. Босс умер раньше, чем рейд развалился.</p>
<p>У Downfall ту же роль выполнял чернокнижник. Он получил 210 тысяч урона, сам восстановил 57 тысяч и дожил до конца.</p></div></div></section>
<section><h2>Что улучшить</h2><div class="two"><div><h3><i class="sw a"></i>Honoko</h3><ul><li>Назначить запасного игрока на Lady Starsong и беречь защитные способности на последнюю минуту.</li><li>Подтянуть АоЕ-урон охотников: в Downfall два охотника нанесли 634 тысячи, здесь 224 тысячи, хотя Solo Pack был занят танкованием.</li><li>Разобрать низкие результаты Megalodon Gangsta, Garry Voland, Laniya Shadow и Skula Ka.</li></ul></div>
<div><h3><i class="sw b"></i>Downfall</h3><ul><li>Назначить второго игрока на подстраховку прерывания {sp("tranq")}.</li><li>Добавить урона по боссам: он на 8% ниже, чем у Honoko.</li><li>Пять хилов при нуле смертей — повод попробовать четырёх.</li></ul></div></div></section>'''
    page("raid.html", "Council of Thorns: Honoko и Downfall", body, "council", "raid")


# ================= охотники =================
def abil(x, i):
    r = defaultdict(lambda: [0, 0, 0])
    for e in x.dmg:
        if e["sourceID"] == i: v = r[x.a(e["abilityGameID"])]; v[0] += x.val(e); v[1] += 1; v[2] += e.get("hitType") == 2
    return r


def casts(x, i):
    r = defaultdict(list)
    for e in x.E:
        if e["type"] == "cast" and e["sourceID"] == i: r[x.a(e["abilityGameID"])].append(x.T(e))
    return r


def timeline(x, i, c, rows=None):
    cs = casts(x, i); waves = [] if rows else [x.T(e) for e in x.E if e["type"] == "cast" and x.a(e["abilityGameID"]) == "Force of Nature"]
    pos = lambda t: f"{t / XMAX * 100:.2f}%"; w = "".join(f'<u style="left:{pos(t)}"></u>' for t in waves)
    rows = rows or [(sp("volley"), "Volley"), (sp("trap"), "Explosive Trap"), (sp("multi"), "Multi-Shot"), (sp("sting"), "Serpent Sting"), (sp("arcane"), "Arcane Shot"), (sp("aimed"), "Aimed Shot"), (sp("sniper"), "Sniper Shot"),
            (sp("rapid"), "Rapid Fire"), (FRENZY(small=True), "Major Frenzy Potion"), (MANA(small=True), "Restore Mana"), (RUNE(small=True), "Dark Rune")]
    h = "".join(f'<div class="row"><div>{l}</div><b>{len(cs[k])}</b><div class="track">{w}{"".join(f"""<i style="left:{pos(t)}" title="{esc(k)} · {mmss(t)}"></i>""" for t in cs[k])}</div></div>' for l, k in rows)
    ax = "".join(f'<span style="left:{pos(t)}">{mmss(t)}</span>' for t in range(0, int(XMAX), 60))
    return f'<div class="wrap"><div class="tl" style="--c:{c}">{h}<div class="row"><div></div><div></div><div class="track axis">{ax}</div></div></div></div>'


def mana(x, i):
    pts, seen = [], -9
    for e in x.E:
        if e.get("sourceID") == i and e.get("resourceActor") == 1 and x.T(e) - seen >= 4:
            for r in e.get("classResources", []):
                if r.get("type") == 0 and r.get("max"): seen = x.T(e); pts.append([round(seen, 1), round(r["amount"] / r["max"] * 100, 1)])
    return pts


def talents():
    s = (HERE / "data" / "talents.js").read_text(encoding="utf-8"); tr = json.loads(s[s.index("{"):s.rindex("}") + 1])["classes"]["Hunter"]
    info = {t["id"]: t for b in tr for t in b["talents"]}
    get = lambda x, i: {t["nodeID"]: t["rank"] for t in x.info[i]["combatantInfo"]["talentTree"]}
    a, b = get(H, LU), get(D, SW); miss = [k for k in {**a, **b} if k not in info]
    if miss: print("Нет в talents.js:", miss)
    def show(m):
        o = ""
        for k in info:
            if k in m or a.get(k) != b.get(k):
                t, n = info[k], m.get(k, 0); tip = f'{t["name"]} ({n}/{t["max"]}): {t["desc"][max(n, 1) - 1]}'
                o += f'<div class="t {"max" if n >= t["max"] else "part"}{" diff" if a.get(k) != b.get(k) else ""}" title="{esc(tip)}" style="background-image:url(https://wow.zamimg.com/images/wow/icons/medium/{esc(t["icon"])}.jpg)"><b>{n}</b></div>'
        return f'<div class="tal">{o}</div>'
    diff = "; ".join(f'«{esc(info[k]["name"])}»: у Luna {a.get(k, 0)}, у Soul Walker {b.get(k, 0)}' for k in info if a.get(k) != b.get(k))
    return show(a), show(b), diff


def gear():
    g = [{q["slot"]: q for q in x.info[i]["combatantInfo"]["gear"] if q["id"]} for x, i in ((H, LU), (D, SW))]; rows = []
    def cell(q):
        if not q: return td('<span class="muted">пусто</span>')
        en = q.get("permanentEnchantName"); q4 = wh("item", q["id"]).get("q") or q.get("quality", 1)
        return td(link("item", q["id"], icon=q["icon"], color=QC.get(q4, "#fff"), sub=f'ур. {q["itemLevel"]}' + (f" · {en}" if en else ""), extra=f'&amp;ench={q["permanentEnchant"]}' if q.get("permanentEnchant") else ""))
    for s, nm in enumerate(SLOT):
        a, b = g[0].get(s), g[1].get(s)
        if s in (3, 18) or not (a or b): continue
        same = a and b and a["id"] == b["id"]
        rows.append([f'<td class="muted">{nm}</td>', cell(a), cell(b), f'<td class="muted">{"одинаково" if same else ""}</td>'])
    return table(["Ячейка", "Luna", "Soul Walker", ""], rows, "gear")


def hunters():
    a, b, ca, cb = abil(H, LU), abil(D, SW), casts(H, LU), casts(D, SW); order = ["volley", "trap", "sting", "multi", "auto", "arcane", "aimed", "sniper"]; rows = []
    mx = max(v[0] / x.dur for x, r in ((H, a), (D, b)) for v in r.values())
    bars = lambda p, q, m, f: f'<td class="pair"><div class="bar a"><i style="width:{p / m * 100:.1f}%" title="Luna: {f(p)}"></i></div><div class="bar b"><i style="width:{q / m * 100:.1f}%" title="Soul Walker: {f(q)}"></i></div></td>'
    for k in order:
        n = SP[k][1]; p, q = a[n][0] / H.dur, b[n][0] / D.dur
        rows.append([td(sp(k, False)), bars(p, q, mx, num), tn(num(p), p > q), tn(num(q), q > p), tn(len(ca[n])), tn(len(cb[n]))])
    ta, tb = sum(H.by[LU].values()), sum(D.by[SW].values()); ra, rb = ta / H.dur - sum(a[SP[k][1]][0] for k in order) / H.dur, tb / D.dur - sum(b[SP[k][1]][0] for k in order) / D.dur
    rows.append([td("Остальное"), bars(ra, rb, mx, num), tn(num(ra)), tn(num(rb)), tn(""), tn("")]); rows.append([td("<b>Всего</b>"), td(""), tn(num(ta / H.dur)), tn(num(tb / D.dur), 1), tn(""), tn("")])
    trows = [[td(t), bars(H.by[LU][t] / ta * 100, D.by[SW][t] / tb * 100, 80, lambda v: f"{v:.0f}%"), tn(f"{H.by[LU][t] / ta * 100:.0f}%"), tn(f"{D.by[SW][t] / tb * 100:.0f}%")] for t in ("Mave Whisperwind", "Baelin Ashleaf", "Elder Sendariel", "Treant", "Lady Starsong")]
    COST = dict(volley=490, trap=520, multi=239, sting=230, sniper=365, arcane=189, aimed=310); eff = []
    for k, c in COST.items():
        n = SP[k][1]; f = lambda r, cs: f"{r[n][0] / len(cs[n]) / c:.1f}".replace(".", ",") if cs[n] else "—"; eff.append([td(sp(k)), tn(c), tn(f(a, ca)), tn(f(b, cb))])
    st = lambda x, i: next(e for e in x.E if e["type"] == "combatantinfo" and e["sourceID"] == i); sa, sb = st(H, LU), st(D, SW)
    ap = lambda x, i: next(e["attackPower"] for e in x.E if e["type"] == "cast" and e["sourceID"] == i and e.get("attackPower"))
    srows = [[td(n), tn(num(p), p > q), tn(num(q), q > p)] for n, p, q in (("Ловкость", sa["agility"], sb["agility"]), ("Рейтинг крита", sa["critRanged"], sb["critRanged"]), ("Сила атаки в начале боя", ap(H, LU), ap(D, SW)), ("Интеллект", sa["intellect"], sb["intellect"]), ("Выносливость", sa["stamina"], sb["stamina"]))]
    RB = {21850, 21564, 23028, 25782, 25894, 25898, 27681, 27683}
    buffs = lambda e: '<div class="kicks">' + "".join(link("spell", q["ability"], icon=q.get("icon"), small=True) for q in e["auras"] if q["ability"] in RB) + "</div>"
    yes, no = "есть", '<span class="muted">нет</span>'
    con = [[td(link("spell", 17538, sub="Elixir of the Mongoose")), td(yes), td(yes)], [td(link("spell", 17627, sub="Distilled Wisdom")), td(yes), td(yes)], [td(link("spell", 1248420, sub="Well Fed")), td(yes), td(yes)],
           [td(link("spell", 1250931, sub="Elixir of Greater Fortitude")), td(no), td(yes)], [td(FRENZY(sub="Major Frenzy Potion")), td("2 раза"), td(no)], [td(MANA(sub="Major Mana Potion")), td(no), td("2 раза")],
           [td(RUNE(sub="Dark Rune")), td(no), td("2 раза")], [td(link("spell", 13241, sub="Goblin Sapper Charge")), td(no), td("1 раз")]]
    t1, t2, diff = talents()
    card = lambda x, i, c, raid: f'<div class="card" style="--c:{c}"><h3>{player(x, i)}</h3><div class="big">{num(sum(x.by[i].values()) / x.dur)}<small>DPS</small></div><p>{pct(x.pct["dps"][x.n(i)])} процентиль WCL · {pct(x.pct["boss"][x.n(i)])} только по боссам</p><p class="muted">{raid} · бой {mmss(x.dur)} · урон {num(sum(x.by[i].values()))}</p></div>'
    body = f'''
<section><h2>Почему у Luna серый лог, а у Soul Walker фиолетовый</h2>
<div class="vs">{card(H, LU, "var(--a)", "Honoko")}<div class="mark">и</div>{card(D, SW, "var(--b)", "Downfall")}</div>
<p class="note">Luna стреляла почти в одну цель на бое, где стоят рядом три босса и постоянно выходят Treant. {sp("volley")} и {sp("trap")} дают около 80% всей разницы в DPS. Вторая причина — мана, которая у Luna кончилась к 2:00. Экипировка отличается мало.</p></section>
<section><h2>Урон по способностям</h2>{HL}{table(["Способность", "DPS", "#Luna", "#Soul Walker", "#Применений Luna", "#Применений Soul"], rows)}
<p>Нажатий в минуту у обоих около 16. Разница не в скорости, а в выборе способностей.</p></section>
<section><h2>Ротация по секундам</h2><p>Каждая метка — одно применение. Тонкие линии показывают {sp("fon")}: через 5 секунд после них выходят Treant.</p>
<h3><i class="sw a"></i>Luna Nightwhisper</h3>{timeline(H, LU, "var(--a)")}
<p>Большая часть нажатий — выстрелы в одну цель. Единственный {sp("volley")} прерван на половине: 3 тика из 6. Даже так он нанёс 9 169 урона, это 7% всего урона за бой.</p>
<h3><i class="sw b"></i>Soul Walker</h3>{timeline(D, SW, "var(--b)")}
<p>{sp("trap")}, затем {sp("volley")}, и так примерно каждые 35 секунд при восстановлении 30 секунд. Между ними {sp("multi")} и {sp("sting")} на трёх боссах.</p></section>
<section><h2>В кого стреляли</h2>{HL}{table(["Цель", "Доля урона", "#Luna", "#Soul Walker"], trows)}
<p>Mave, Baelin и Elder Sendariel в обоих рейдах стояли в 3–5 метрах друг от друга. У Luna были те же условия для урона по площади.</p></section>
<section><h2>Мана</h2>{HL}{chart("Запас маны, %", [dict(name="Luna", color="#3987e5", pts=mana(H, LU)), dict(name="Soul Walker", color="#d95926", pts=mana(D, SW))], [dict(x=120, text="2:00, у Luna почти пусто")])}
<p>Luna выпила {FRENZY(small=True)} вместо маны. Soul Walker восстановил 5 119 маны с помощью {MANA(small=True)} и {RUNE(small=True)}.</p>
<h3>Сколько урона даёт 1 единица маны</h3>{table(["Способность", "#Мана", "#Luna", "#Soul Walker"], eff)}
<p>{sp("arcane")}, {sp("aimed")} и {sp("sniper")} забрали у Luna около 63% потраченной маны и принесли 20% урона.</p><p class="muted">Стоимость указана без учёта талантов. Урон {sp("multi")}, {sp("volley")} и {sp("trap")} зависит от числа целей.</p></section>
<section><h2>Зелья, эликсиры и еда</h2>{table(["Расходник", "Luna", "Soul Walker"], con)}
<h3>Баффы рейда на начало боя</h3><div class="two"><div><p><i class="sw a"></i>Luna</p>{buffs(sa)}</div><div><p><i class="sw b"></i>Soul Walker</p>{buffs(sb)}</div></div>
<p>У Luna весь бой был ещё и боевой крик. С баффами рейда Luna повезло больше.</p></section>
<section><h2>Характеристики и экипировка</h2>{table(["Характеристика", "#Luna", "#Soul Walker"], srows)}
<p>У Soul Walker больше ловкости и крита, у Luna выше сила атаки. Арбалет одинаковый. Такая разница не объясняет двукратный разрыв.</p>{gear()}</section>
<section><h2>Таланты</h2><p>Отличия обведены оранжевым. {diff}. Наведи курсор, чтобы прочитать описание.</p>
<div class="two"><div><h3><i class="sw a"></i>Luna</h3>{t1}</div><div><h3><i class="sw b"></i>Soul Walker</h3>{t2}</div></div></section>
<section><h2>Что менять Luna</h2><ol class="todo">
<li>Ставить {sp("trap")} под трёх боссов и сразу давать {sp("volley")}. Повторять по восстановлению и не прерывать стрельбу раньше 6 секунд.</li>
<li>Держать {sp("sting")} на Mave, Baelin и Elder Sendariel.</li>
<li>Жать {sp("multi")} вместо {sp("aimed")}: у них общее восстановление. {sp("arcane")} оставить на случай, когда маны с избытком.</li>
<li>Пить {MANA(small=True)} и {RUNE(small=True)} заранее, примерно с 1:15, а не ждать пустой маны.</li>
<li>Вынести на панель {sp("taunt6")} 6 ранга. В конце боя Luna пыталась забрать Lady Starsong вторым рангом, и босс продолжил бить хилов.</li></ol>
<p class="note">Если потратить ману с Arcane и Aimed на 7 Volley и 8 ловушек, DPS вырастет примерно до 800 и выше. Это грубая оценка: она зависит от того, сколько Treant живы в этот момент.</p>
<h3>Что может улучшить Soul Walker</h3><p>За весь бой ни разу не нажат {sp("rapid")}. Автоматическая стрельба несколько раз прерывалась на 13–18 секунд, в основном рядом с установкой ловушек.</p></section>'''
    page("hunters.html", "Council of Thorns: Luna Nightwhisper и Soul Walker", body, "council", "hunters")

