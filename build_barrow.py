"""docs/barrow.html: шпаргалка Luna на Barrow Deeps. Тайминги сняты с логов топов (barrow.json), тексты написаны руками.
Логи и API не нужны: python build_barrow.py. Вызывается и из build_site.py."""
import build_compare as C, compare_data as CD
from build_compare import HERE, MANA, RUNE, FRENZY, esc, link, mmss, pct, shell, table, td
from build_guide import AIMED, ARCANE, BREADTH, ELUNE, KILLING, MULTI, RAPID, SNIPER, STING, TRAP, VOLLEY, s
from common import jload, jsave

DB = jload(HERE / "barrow.json")
frenzy, mana, rune = (lambda: FRENZY(small=True, name="Major Frenzy Potion")), (lambda: MANA(small=True, name="Major Mana Potion")), (lambda: RUNE(small=True, name="Dark Rune"))
it = lambda i, n: link("item", i, name=n, small=True)
LANES = [("Rapid Fire", lambda: s(RAPID)), ("Blackhand's Breadth", lambda: s(BREADTH)), ("Major Frenzy Potion", frenzy), ("Dark Rune", rune), ("Restore Mana", mana), ("Sniper Shot", lambda: s(SNIPER)), ("Aimed Shot", lambda: s(AIMED)), ("Multi-Shot", lambda: s(MULTI)), ("Volley", lambda: s(VOLLEY)), ("Explosive Trap", lambda: s(TRAP))]


# ---------- граф приоритетов ----------
def flow(start, steps, last):
    li = "".join(f'<li><div class="ask"><b>{q}</b>{f"<small>{h}</small>" if h else ""}</div><span class="yes">{y}</span><div class="act">{a}<small>{w}</small></div><span class="no">{n}</span></li>' for q, h, y, a, w, n in steps)
    return f'<div class="flowbox"><p class="start">{start}</p><ol class="flow">{li}</ol><p class="loop">{last}</p></div>'


def flows():
    one = flow("Освободились руки? Начинай сверху", [
        (f"Serpent Sting спал с цели?", "и цель проживёт дольше 6 секунд", "да", s(STING), "Мгновенно, 230 маны. За 15 секунд около 1700 урона: лучший выстрел на единицу маны", "нет, висит"),
        ("Aimed Shot готов?", "восстановление 6 секунд", "да", s(AIMED), "Чтение 2 секунды, около 1470 урона", "нет"),
        ("Sniper Shot готов и можно стоять 4 секунды?", "восстановление 15 секунд", "да", s(SNIPER), "Чтение 4 секунды, около 1600 урона. На бегу и перед перемещением не начинай", "нет"),
        ("Arcane Shot готов?", "у топов раз в 4,5 секунды", "да", s(ARCANE), "Мгновенно, около 730 урона. Главный выстрел на бегу", "нет")],
        f'Ничего не готово: стой, пусть летит {s(AUTO)}. Потом снова сверху')
    two = flow("Целей две или три? Начинай сверху", [
        ("На какой-то цели нет Serpent Sting?", "и она проживёт дольше 6 секунд", "да", s(STING), "Повесь на каждую и обновляй раз в 15 секунд", "висит на всех"),
        ("Multi-Shot готов?", "делит восстановление с Aimed Shot", "да", s(MULTI), "Мгновенно, до трёх целей. Здесь он заменяет Aimed Shot", "нет"),
        ("Arcane Shot готов?", "", "да", s(ARCANE), "По главной цели", "нет"),
        ("Можно стоять 4 секунды?", "и Sniper Shot готов", "да", s(SNIPER), "По главной цели", "нет")],
        f'Стой, пусть летит {s(AUTO)}. Потом снова сверху')
    pack = flow("Выбежала пачка? Начинай сверху", [
        ("Explosive Trap готов?", "восстановление 30 секунд", "да", s(TRAP), "Клади туда, где стоит пачка, до Volley", "нет"),
        ("Volley готов?", "восстановление 30 секунд", "да", s(VOLLEY), "6 секунд стоя, радиус 8 метров. Не прерывай движением", "нет"),
        ("Multi-Shot готов?", "восстановление 6 секунд", "да", s(MULTI), "Между Volley и ловушкой", "нет")],
        "Пачка кончилась: вернись к графу на одну цель")
    return one, two, pack


AUTO = C.SP["auto"][0]


def cycle():
    """Первые 31 секунда реального боя: полоса слева от значка показывает чтение."""
    p = DB["3491"]["top"]; a, z = -3, 32; x = lambda t: f"{(t - a) / (z - a) * 100:.2f}%"
    row = lambda n, i, cast: f'<div class="row"><div>{s(i)}</div><div class="track">' + "".join((f'<em style="left:{x(max(a, t - cast))};width:{(t - max(a, t - cast)) / (z - a) * 100:.2f}%"></em>' if cast else "") + f'<img style="left:{x(t)}" src="https://wow.zamimg.com/images/wow/icons/medium/{esc(C.wh("spell", i).get("i"))}.jpg" alt="{t:.0f} с" title="{esc(n)} · {t:.1f} с">' for t in p["casts"].get(n, []) if t < z) + "</div></div>"
    ax = "".join(f'<span style="left:{x(t)}">{t} с</span>' for t in range(0, 31, 5))
    return f'<div class="wrap" tabindex="0"><div class="tl cyc">{row("Serpent Sting", STING, 0)}{row("Aimed Shot", AIMED, 2)}{row("Sniper Shot", SNIPER, 4)}{row("Arcane Shot", ARCANE, 0)}<div class="row"><div></div><div class="track axis">{ax}</div></div></div></div>'


# ---------- лента босса ----------
def lanes(b, zones):
    me, top = DB[b].get("me"), DB[b]["top"]; mx = max(p["dur"] for p in (me, top) if p); x = lambda t: f"{t / mx * 100:.2f}%"
    z = "".join(f'<s style="left:{x(f)};width:{(min(t, mx) - f) / mx * 100:.2f}%"></s>' for f, t, _ in zones); out = ""
    for k, l in LANES:
        q = [(p, c) for p, c in ((me, "a"), (top, "b")) if p]
        if not any(p["casts"].get(k) for p, _ in q): continue
        out += f'<div class="row"><div>{l()}</div><div class="track">{z}' + "".join(f'<i class="{c}" style="left:{x(t)}" title="{esc(p["name"])}: {k} · {mmss(t)}"></i>' for p, c in q for t in p["casts"].get(k, [])) + "</div></div>"
    names = f'<div class="row zn"><div></div><div class="track axis">' + "".join(f'<span style="left:{x((f + min(t, mx)) / 2)}">{n}</span>' for f, t, n in zones) + "</div></div>" if zones else ""
    ax = "".join(f'<span style="left:{x(t)}">{mmss(t)}</span>' for t in range(0, int(mx), 30 if mx < 330 else 60))
    url = lambda p: f'https://forever.warcraftlogs.com/reports/{p["code"]}?fight={p["fight"]}'
    leg = "".join(f'<span><i class="sw {c}"></i><a href="{url(p)}" target="_blank" rel="noopener">{esc(p["name"])}</a>: {p["dps"]} DPS, бой {mmss(p["dur"])}</span>' for p, c in ((me, "a"), (top, "b")) if p)
    return f'<div class="legend">{leg}</div><div class="wrap" tabindex="0"><div class="tl duo">{names}{out}<div class="row"><div></div><div class="track axis">{ax}</div></div></div></div>'


NOTE = {"3491": "Jon Bowsjones нажал Rapid Fire за секунду до пулла, поэтому на ленте его нет."}


def boss(b, slug, name, p, goal, key, plan, zones=(), extra=""):
    head = f'{pct(p) if p is not None else ""}'
    return f'''<section id="{slug}"><h2 class="bh"><img src="{CD.icon(dict(slug=slug, enc=b))}" alt="">{name} {head}</h2><p class="goal">{goal}</p><p class="note"><b>Главное.</b> {key}</p>
{table(["Время", "Что делать"], [[td(t), td(w)] for t, w in plan], "plan")}{extra}{lanes(b, zones)}{f"""<p class="muted">{NOTE[b]}</p>""" if b in NOTE else ""}</section>'''


def bosses():
    burst = f"{s(RAPID)} {s(ELUNE)} {s(BREADTH)}"
    opener = lambda t="0:03": (t, f"Все усиления сразу: {burst} {frenzy()}")
    g = lambda now, p75, p95: f"Сейчас {now} DPS. Фиолетовый от {p75}, оранжевый от {p95}."
    B = [
        ("3491", "chillhowl", "Chillhowl", 57, g(554, "~650", 762), "Одна цель и короткий бой. Начало у тебя уже правильное, дальше не хватает маны и непрерывной стрельбы.", [
            ("0:00", "Открытие из общей схемы"), opener(), ("0:40", f"{rune()}: к 1:30 у тебя оставалось 20% маны"),
            ("0:48 и 0:56", f"Здесь у тебя были паузы 7 и 5 секунд, у топов их нет. На бегу жми {s(ARCANE)} и {s(STING)}"), ("1:20", f"Не береги ману: до конца боя {s(AIMED)} и {s(SNIPER)} по готовности")]),
        ("3486", "elder", "Elder Tangleclaw", 65, g(523, "~580", 705), f"Топы набирают урон на пачках Raging Rumbler. У тебя за бой одна {s(VOLLEY)} и ни одного {s(MULTI)}.", [
            ("0:03", f"Все усиления сразу, не береги их до пачек: {burst} {frenzy()}"), ("0:18", "Первый тотем: переключись и помоги сбить"), ("0:22", f"Первые Raging Rumbler: {s(TRAP)}, затем {s(MULTI)}"),
            ("0:32", f"{s(VOLLEY)} по пачке"), ("0:36–1:00", f"Босс, граф на одну цель"), ("1:02", f"Water Totem: сбить, затем {s(TRAP)} и {s(VOLLEY)} около 1:10"), ("1:25", rune()), ("1:35", f"Тотем и новая пачка: {s(TRAP)}, {s(MULTI)}"), ("1:47", f"{s(VOLLEY)}, дальше {s(MULTI)} до конца пачки"), ("2:05", f"{frenzy()} снова готов. Если маны меньше четверти, вместо него {mana()}")], [(16, 34, "пачка"), (62, 80, "пачка"), (95, 125, "пачка")]),
        ("3489", "khalith", "Khalith the Dreadspinner", 60, g(530, "~625", 781), f"Две цели весь бой: Khalith и Broodweaver Arrax. Работает второй граф, {s(MULTI)} вместо {s(AIMED)}.", [
            ("0:00", f"{s(STING)} на обе цели"), opener("0:05"), ("0:11", f"{s(MULTI)} и дальше каждые 6 секунд"), ("0:16, 0:31…", f"Обнови {s(STING)} на обеих, так каждые 15 секунд"), ("0:40", f"{rune()}: у тебя мана кончилась уже к 2:00"), ("2:07", f"{mana()}"), ("2:42", f"Вторая {rune()}, если бой ещё идёт")]),
        ("3483", "well", "Well of Sorrow", 54, g(709, "~840", 1001), "Получи Power Overwhelming в первую раздачу. С ним выстрелы бесплатные, а скорость растёт на 3% каждые 3 секунды. У топов он с 0:14, у тебя с 2:16.", [
            ("До пулла", "Договорись с рейдом, что первая раздача твоя, и предупреди хилов: урон от эффекта растёт"), ("0:03", f"{burst} {frenzy()}. Можно придержать до 0:16, как топ-1, если эффект точно твой"),
            ("0:11", "Босс начинает читать Power Overwhelming. Радиус 8 метров: стой рядом с теми, кто его берёт"), ("0:14", "Эффект на тебе. Мана больше не тратится, руны и зелья маны не нужны"),
            ("0:44, 1:15, 1:45, 2:15", "Следующие раздачи, если первая досталась не тебе"), ("0:30, 1:10, 1:50", f"Выходят Corrupted Tear: {s(STING)} на них и {s(MULTI)}"), ("2:05", f"{frenzy()} второй раз")], [(14, 20, "1-я"), (44, 50, "2-я"), (75, 81, "3-я"), (105, 111, "4-я"), (135, 141, "5-я")],
            '<p class="muted">На ленте отмечены раздачи Power Overwhelming. То, что эффект достаётся стоящим рядом, не написано в логе прямо: это вывод из радиуса 8 метров и из того, что получают его обычно трое. Проверьте на первом пулле.</p>'),
        ("3484", "amethrax", "Amethrax", 99, "Сейчас 814 DPS. Порог оранжевого 757 уже взят.", "Твой лучший бой. Повтори его, поправив две мелочи.", [
            ("0:00", "Открытие из общей схемы"), ("0:04", f"Все усиления сразу. {s(BREADTH)} в прошлый раз был только на 1:18, жми его здесь же"), ("0:40", f"{rune()}: к 1:30 оставалось 26% маны"), ("До конца", "Граф на одну цель, без пауз")]),
        ("3487", "dellynar", "Del'lynar Songwood", 78, g(512, "~505", 614) + " Фиолетовый уже есть.", f"В бою две вынужденные паузы, они есть и у топов. Урон делается между ними: у тебя 3 {s(SNIPER)}, у топов 5–6.", [
            ("0:00", "Начинай сразу: в прошлый раз первый выстрел был только на 0:07"), opener("0:05"), ("0:37", rune()), ("0:44", f"Обнови {s(STING)}: он тикает, пока ты не стреляешь"), ("0:47–0:57", f"Пауза. Сразу после неё {s(AIMED)} и {s(SNIPER)}"), ("1:46", f"Снова обнови {s(STING)}"), ("1:49–1:57", "Вторая пауза"), ("2:10", f"{frenzy()} или {mana()}, смотря чего не хватает")], [(47, 57, "пауза"), (109, 117, "пауза")]),
        ("3485", "ravus", "Ravus and Darlissa", 58, g(429, "~505", 631), f"Держи {s(STING)} на обоих. У топов около 100 тиков за бой такой длины, у тебя 60.", [
            ("За 2 минуты до пулла", f'{it(9224, "Potion of Demon Slaying")}: действует 5 минут, к пуллу зелье снова готово'), ("0:00", f"{s(STING)} на обоих"), opener("0:12"), ("0:15, 0:30…", f"Обновляй {s(STING)} на обоих каждые 15 секунд"),
            ("Боссы рядом", f"{s(MULTI)} вместо {s(AIMED)}, как у топ-1. Стоят далеко друг от друга: {s(AIMED)} по Darlissa"), ("0:43", rune()), ("1:17", f"Здесь у тебя была пауза 13 секунд, у топов её нет. На бегу {s(ARCANE)} и {s(STING)}"), ("2:16", f"{mana()}: в прошлый раз мана кончилась к 2:30"), ("2:45", f"Вторая {rune()}")]),
        ("3490", "sonya", "Sonya Darkhallow", 15, "Сейчас 393 DPS. Фиолетовый от 528, оранжевый от 593.", f"Здесь самый большой разрыв. {s(RAPID)} за бой нужен дважды, у тебя был один. После каждой паузы возвращайся к стрельбе сразу: ты молчишь 103 секунды, топы 56–70.", [
            opener(), ("0:40", rune()), ("0:44", f"Обнови {s(STING)} перед паузой"), ("0:47–1:10", "Пауза. Заранее займи место, чтобы начать с Sniper Shot"), ("1:47", f"Снова {s(STING)}"), ("1:50–2:12", "Вторая пауза"), ("2:10", f"{mana()}"), ("2:55", f"{rune()}, начинается третья пауза"), ("3:20–3:35", f"Вышел Avatar of Vengeance: {s(RAPID)} {s(ELUNE)} и все выстрелы в него"), ("4:15", f"Вторая {mana()}"), ("4:25", f"Снова Sonya: {s(STING)}, {s(SNIPER)}, обычный граф"), ("4:57", f"Третья {rune()}")], [(47, 70, "пауза"), (110, 132, "пауза"), (175, 205, "пауза"), (210, 265, "Avatar")]),
        ("3488", "umbrinoth", "Umbrinoth", None, "Ещё не убит. Охотники с твоим ilvl в топе делают 810–960 DPS, бой длится около 8 минут.", "Длинный бой: выигрывает тот, у кого не кончилась мана. Чередуй руны и зелья, начиная с первой минуты.", [
            ("За 2 минуты до пулла", f'{it(9224, "Potion of Demon Slaying")}'), ("0:02, 3:03, 6:15", f"{s(RAPID)} и {s(ELUNE)}, каждые 3 минуты"), ("0:30, 2:32, 4:33, 6:33", f"{rune()}, каждые 2 минуты"), ("1:21, 3:24, 5:24, 7:24", f"{mana()}, каждые 2 минуты. Frenzy здесь не нужен"),
            ("1:45–2:50", f"Fel Imp: {s(VOLLEY)}, {s(TRAP)}, {s(MULTI)}"), ("3:05–3:45", "Enraged Felguard: переключись на него"), ("5:15–7:00", f"Felhunter или Enraged Felguard, порядок у рейдов разный. По пачке {s(VOLLEY)}"), ("С 7:00", f"Последние Fel Imp: {s(VOLLEY)}, затем босс")], [(105, 170, "Fel Imp"), (185, 225, "Felguard"), (375, 430, "Felguard"), (460, 480, "Imp")])]
    return B


def build():
    one, two, pack = flows(); B = bosses()
    menu = '<nav class="bosses" aria-label="Босс"><a href="#rotation">Ротация</a>' + "".join(f'<a href="#{b[1]}"><img src="{CD.icon(dict(slug=b[1], enc=b[0]))}" alt="">{b[2]}</a>' for b in B) + "</nav>"
    op = table(["Время", "Что нажать", "Зачем"], [[td(a), td(b), td(c)] for a, b, c in (
        ("−0:04", s(SNIPER), "Читается 4 секунды и прилетает на пулле. Договорись с танком"), ("0:00", s(STING), "Мгновенно, сразу после Sniper Shot"), ("0:02", s(ARCANE), "Мгновенно"),
        ("0:03", f"{s(RAPID)} {s(ELUNE)} {s(BREADTH)} {frenzy()}", "Все четыре вместе, чтобы усиления сложились"), ("0:05", s(AIMED), "Дальше по графу"), ("0:15", s(STING), "Обновить, когда спадёт"), ("0:16", s(SNIPER), "Снова готов"))], "plan")
    body = f'''{menu}
<section id="rotation"><h2>Barrow Deeps: шпаргалка для Luna</h2><p>Собрана по твоим убийствам 24 декабря и 27 боям охотников Marksmanship из топ-100. Время боссов указано под темп вашего рейда.</p>
<div class="tiles"><div class="tile"><b>0:03</b><span>все усиления сразу, на каждом боссе</span></div><div class="tile"><b>0:40</b><span>первая Dark Rune, раньше чем кончится мана</span></div><div class="tile"><b>15 секунд</b><span>обновляй Serpent Sting на каждой цели</span></div><div class="tile"><b>Целей две?</b><span>Multi-Shot вместо Aimed Shot</span></div></div></section>
<section><h2>Что нажать сейчас: одна цель</h2><p>Каждый раз иди сверху вниз и жми первое, что подходит.</p>{one}</section>
<section><h2>Что нажать сейчас: несколько целей</h2><div class="two"><div><h3>Две или три цели</h3><p class="muted">Khalith, Ravus и Darlissa, слёзы на Well of Sorrow</p>{two}</div><div><h3>Пачка</h3><p class="muted">Raging Rumbler на Elder, Fel Imp на Umbrinoth</p>{pack}</div></div>
<p class="note"><b>Умер моб с твоим Serpent Sting?</b> Сработает {s(KILLING)}: следующий выстрел за 20 секунд наносит на 20% больше. Потрать его на Sniper Shot или Aimed Shot.</p></section>
<section><h2>Открытие боя</h2>{op}</section>
<section><h2>Как это выглядит в бою</h2><p>Первые 30 секунд <a href="https://forever.warcraftlogs.com/reports/{DB["3491"]["top"]["code"]}?fight={DB["3491"]["top"]["fight"]}" target="_blank" rel="noopener">Jon Bowsjones на Chillhowl</a>: твой ilvl, {DB["3491"]["top"]["dps"]} DPS. Значок показывает выстрел, полоса перед ним — чтение.</p>{cycle()}<p>Видно ритм: Sniper Shot каждые 18 секунд, между ними по два Aimed Shot, а Arcane Shot закрывает промежутки.</p></section>
<section><h2>Мана и зелья</h2><ul><li>{rune()} на 0:40 и затем каждые 2 минуты. У рун своё восстановление, зельям они не мешают.</li><li>{frenzy()} на пулле. Следующее зелье можно выпить через 2 минуты: обычно это уже {mana()}.</li><li>До боя: {it(13452, "Elixir of the Mongoose")}, {it(12460, "Juju Might")}, {link("spell", 1250931, name="Elixir of Greater Fortitude", small=True)}, настой и еда на ловкость.</li></ul>
<h3>О чём попросить рейд</h3><ul><li><b>Sunder Armor и Faerie Fire на твою цель</b> с первых секунд. Без них броня съедала 27–31% твоего Auto Shot, у топов обычно 10–20%. Хуже всего было на Khalith, Elder, Well и Chillhowl.</li><li><b>На Ravus и Darlissa</b> Sunder нужен и на Darlissa: по ней идёт основной твой урон.</li><li><b>Arcane Brilliance</b>, если в рейде есть маг.</li></ul></section>
<p class="lead">Дальше боссы. На лентах сверху твои нажатия, снизу охотник из топа. Время у каждого своё, от начала его боя.</p>
{"".join(boss(*b) for b in B)}'''
    luna = next((f"{d}/luna.html" for d in reversed(CD.RAIDS) if (HERE / "docs" / d / "luna.html").exists()), "")
    nav = f'<nav><a href="index.html">Все даты</a><a href="{luna}">Luna и Soul Walker</a><a href="2026-12-26/guide.html">Гайд Wild King</a><a href="barrow.html" aria-current=page>Barrow Deeps</a></nav>'
    (HERE / "docs" / "barrow.html").write_text(shell("Barrow Deeps: шпаргалка для Luna", nav, body, "assets/", luna), encoding="utf-8"); jsave(C.WF, C.WH); print("barrow.html готов")


if __name__ == "__main__": build()
