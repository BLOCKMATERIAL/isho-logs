"""guide.html: личный гайд Luna на The Wild King. Числа взяты из разбора боёв Luna и топовых охотников, тексты написаны руками.
Ленты применений строятся, если логи есть в data/logs, поэтому без них страница не пересобирается."""
import build_compare as C
from build_compare import HERE, MANA, RUNE, FRENZY, link, page, table, td, tn

DATE = "2026-12-26"
ME, TOP, LONG = ("Luna Nightwhisper", "G2PX7zv9nByHcZrF_67"), ("Reek Monster", "FVpWCf2KTqJB6Ggr_40"), ("Westpanda One", "fArFCxD8XJWg9b6B_5")
it = lambda i, **k: link("item", i, **k)
STING, AIMED, ARCANE, SNIPER, MULTI, AUTO, VOLLEY, TRAP = 13555, 20904, 14287, 1310786, 2643, 75, 14295, 14317
RAPID, ELUNE, BREADTH, MARK, KILLING = 3045, 1259799, 1318944, 14325, 415405
EN = {STING: "Serpent Sting", AIMED: "Aimed Shot", ARCANE: "Arcane Shot", SNIPER: "Sniper Shot", MULTI: "Multi-Shot", AUTO: "Auto Shot", VOLLEY: "Volley", TRAP: "Explosive Trap", RAPID: "Rapid Fire", ELUNE: "Elune's Light", BREADTH: "Blackhand's Breadth", MARK: "Hunter's Mark", KILLING: "Rapid Killing"}
s = lambda i: link("spell", i, name=EN[i], small=True)  # в тексте и логах названия английские, подсказка по наведению русская
frenzy, mana, rune = (lambda: FRENZY(small=True, name="Major Frenzy Potion")), (lambda: MANA(small=True, name="Major Mana Potion")), (lambda: RUNE(small=True, name="Dark Rune"))


def ready(): return all((HERE / "data" / "logs" / q / "events.jsonl").exists() for _, q in (ME, TOP, LONG))


def lanes():
    rows = [(s(STING), "Serpent Sting"), (s(AIMED), "Aimed Shot"), (s(SNIPER), "Sniper Shot"), (s(ARCANE), "Arcane Shot"), (s(RAPID), "Rapid Fire"), (s(ELUNE), "Elune's Light"),
            (frenzy(), "Major Frenzy Potion"), (mana(), "Restore Mana"), (rune(), "Dark Rune")]
    L = [(n, C.Log(q, ["Valdrus Blackthorne"])) for n, q in (ME, TOP, LONG)]; C.XMAX = max(x.dur for _, x in L); note = ("749 DPS до смерти на 3:43", "бой 3:33, 1089 DPS", "бой 7:37, 975 DPS")
    return "".join(f'<h3>{C.player(x, x.id(n))} <span class="muted">{t}</span></h3>{C.timeline(x, x.id(n), c, rows)}' for (n, x), t, c in zip(L, note, ("var(--a)", "var(--b)", "var(--b)")))


def build():
    drink = table(["Что", "Когда", "Как и зачем"], [
        [td(it(13511, sub="Flask of Distilled Wisdom")), td("До боя, один раз за вечер"), td("+2000 маны на 2 часа, после смерти не пропадает. Настой можно держать только один. Для долгого боя он тебе полезнее настоя на крит.")],
        [td(it(13452, sub="Elixir of the Mongoose")), td("До боя, раз в час"), td("+25 ловкости и +2% крита. Был у тебя и у всех пяти топов.")],
        [td(link("spell", 1248420, sub="Well Fed")), td("До боя"), td("Еда на ловкость.")],
        [td(link("spell", 1250931, sub="Elixir of Greater Fortitude")), td("До боя, раз в час"), td("+400 здоровья. У тебя его не было, а руны тратят здоровье.")],
        [td(it(12460, sub="Juju Might")), td("Прямо перед пуллом"), td("+40 силы атаки на 10 минут. Его пили трое из пяти топов. Если нет, не страшно.")],
        [td(FRENZY(sub="Major Frenzy Potion")), td("<b>0:02</b>"), td("+80 силы атаки на 30 секунд. Только на пулле, вместе с Rapid Fire. Дальше пей ману: у этих зелий, судя по логам, общее восстановление 2 минуты.")],
        [td(RUNE(sub="Dark Rune")), td("<b>0:45, 2:45, 4:45</b>"), td("900–1500 маны за 600–1000 здоровья. Пей, когда не хватает 1500 маны и здоровья больше 3500. Восстановление 2 минуты, отдельное от зелий: можно пить оба.")],
        [td(MANA(sub="Major Mana Potion")), td("<b>2:05, 4:05, 6:05</b>"), td("1350–2250 маны. Пей, когда не хватает 2300, не жди нуля: чем раньше первое, тем больше успеешь.")]])
    plan = table(["Время", "Что происходит", "Что делать"], [
        [tn("−0:05"), td("Отсчёт"), td(f"Проверь, что включены Track Humanoids, Aspect of the Hawk и Trueshot Aura. {s(MARK)} на босса, начинай {s(SNIPER)}: он читается 4 секунды. Для этого договорись с танком, чтобы не сорвать босса. Если нельзя, выстрели сразу после пулла.")],
        [tn("0:00"), td("Пулл"), td(f"{s(STING)}, затем сразу {s(RAPID)}, {s(ELUNE)}, {s(BREADTH)} и {frenzy()}.")],
        [tn("0:03"), td("Пятнадцать секунд Rapid Fire"), td(f"{s(AIMED)} и {s(ARCANE)} по восстановлению, около 0:15 снова {s(SNIPER)}. Стой на месте: здесь твой самый большой урон.")],
        [tn("0:25"), td("Первая форма босса, порядок случайный"), td("Обычная ротация. Что делать в каждой форме, написано ниже.")],
        [tn("0:45"), td("Мана около 75%"), td(f"{rune()}")],
        [tn("1:30"), td("65% здоровья. Начинают выходить Wild Spirit, один раз в 8 секунд"), td(f"{s(STING)} на каждого духа, остальные выстрелы в босса.")],
        [tn("2:05"), td("Зелье снова готово"), td(f"{mana()}")],
        [tn("2:40"), td("43% здоровья. Босс 15 секунд превращается в Wild Form"), td("Урон по нему проходит, стреляй. Но духи к 2:55 должны быть мертвы: в прошлый раз здесь взорвались двое, и к 3:02 у тебя осталось 276 здоровья.")],
        [tn("2:45"), td("Вторая руна"), td(f"{rune()}, если здоровья больше 3500. Иначе подожди лечения.")],
        [tn("3:02"), td("Rapid Fire снова готов"), td(f"{s(RAPID)} и {s(ELUNE)}. Если дух уже рядом с тобой, сначала добей его.")],
        [tn("4:05"), td("Последняя фаза"), td(f"{mana()}, на 4:45 {rune()}")],
        [tn("5:02"), td("Аксессуар снова готов"), td(f"{s(BREADTH)}: у него восстановление 5 минут.")],
        [tn("6:02"), td("Если бой ещё идёт"), td(f"Третий {s(RAPID)} с {s(ELUNE)}, затем {mana()}")]])
    prio = f'''<ol class="todo">
<li>{s(STING)} <b>всегда висит на боссе.</b> Действует 15 секунд, обновляй на последних. У тебя он висел около 80% времени, у топов 92–93%.</li>
<li>{s(AIMED)} <b>по восстановлению, каждые 6 секунд.</b> У тебя 4,3 в минуту, у топов 6–7.</li>
<li>{s(SNIPER)} <b>каждые 15 секунд, когда можно стоять 4 секунды.</b> Самый сильный выстрел: у тебя в среднем 2099 урона.</li>
<li>{s(ARCANE)} <b>между ними.</b> Мгновенный, поэтому оставляй его на движение.</li>
<li>{s(AUTO)} <b>идёт сам, пока ты стоишь.</b> Это 40% твоего урона. Останавливает его движение, поэтому перемещайся коротко и сразу после выстрела.</li></ol>
<p>{s(MULTI)} делит восстановление с Aimed Shot. На одной цели жми Aimed, Multi только по двум целям и больше.</p>
<p class="note"><b>Зачем вешать Serpent Sting на духов.</b> Когда умирает цель с твоим Serpent Sting, срабатывает {s(KILLING)}: следующий выстрел в течение 20 секунд наносит на 20% больше. Потрать его на Sniper или Aimed.</p>'''
    forms = table(["Форма", "Чем опасна", "Что делать"], [
        [td("<b>Паук</b>"), td("Malignancy, коконы Silken Tomb"), td(f"Помоги сбить коконы: одна {s(VOLLEY)}, если их несколько рядом. Это плюс 30–50 DPS за бой.")],
        [td("<b>Ворон</b>"), td("Dreadful Screech: страх на 5 секунд"), td("Не начинай Sniper Shot прямо перед криком.")],
        [td("<b>Громовой ящер</b>"), td("Savage Slam: удар и оглушение в радиусе 15 метров. Chain Lightning прыгает по соседям"), td("Держись дальше 15 метров от того, в кого прыгает босс, и не стой вплотную к другим.")],
        [td("<b>Wild Form</b>, с 43%"), td("Chain Lightning, Malignancy и Dire Laceration до конца боя"), td("Стой отдельно. Духи продолжают выходить, поэтому Fixate здесь самый опасный.")]])
    t = lambda i, n: link("spell", i, name=n, small=True); hum, ele, und, dra, gia, bea = t(19883, "Track Humanoids"), t(19880, "Track Elementals"), t(19884, "Track Undead"), t(19879, "Track Dragonkin"), t(19882, "Track Giants"), t(1494, "Track Beasts")
    track = table(["Босс", "Что включить", "Менять в бою"], [[td(f"<b>{a}</b>"), td(b), td(c)] for a, b, c in (
        ("The Wild King", hum, "Не надо. Никто из пяти топов не менял."),
        ("Bandalar, Anara Chillwind, Elder Minderel, Tracker Stillwind, Council of Thorns", hum, "Не надо"),
        ("Old Gloomlurker, Ancient of Decay", ele, "Не надо"),
        ("Gharalis, Kathris", und, "Не надо"),
        ("Onyxia, Nythus", dra, "Не надо. Включи до пулла."),
        ("Time-Lost Battalion", f"{gia} на Basaltus, {dra} на Astraea, {hum} на Vaelorian", "Да, вместе со сменой цели"),
        ("Sylvestris Dusksong", f"{hum} на Sylvestris, {bea} на Stormwraith", "Да, если надолго переходишь на другую цель"))])
    body = f'''
<section><h2>The Wild King: гайд для Luna</h2><p>Собран по твоей лучшей попытке и по пяти убийствам топовых охотников. Время указано под темп вашего прошлого рейда, при большем уроне фазы придут раньше: смотри на проценты здоровья.</p>
<div class="tiles"><div class="tile"><b>0:02 и 3:02</b><span>Rapid Fire и Elune's Light</span></div><div class="tile"><b>0:45, 2:45, 4:45</b><span>Dark Rune</span></div><div class="tile"><b>2:05, 4:05, 6:05</b><span>зелье маны</span></div><div class="tile"><b>Fixate на тебе</b><span>отойди, Serpent Sting, добей вблизи</span></div></div></section>
<section><h2>Если на тебе Fixate</h2><p>В прошлый раз дух шёл за тобой 31 секунду. По нему прошло только 58 твоего урона, и он взорвался, когда у него оставалось 1324 здоровья из 14 241.</p>
<ol class="todo"><li><b>Сразу отходи</b> от духа и от рейда. Взрыв задевает тех, кто рядом: в тот раз досталось ещё троим.</li><li><b>Скажи в голос</b>, что дух на тебе.</li><li><b>Повесь на него</b> {s(STING)} и стреляй дальше по боссу, пока дух далеко.</li><li><b>Дух подходит близко или живёт дольше 10–15 секунд?</b> Переключайся и добивай: {s(ARCANE)}, {s(AIMED)}. Умер, вернись к боссу.</li></ol>
<p class="note"><b>Как у топов.</b> Bowgo Tv трижды получал Fixate и почти не стрелял по духам, Flemming Flitsbue только вешал Serpent Sting: рейд убивал духа примерно за 15 секунд. У вас дух за тобой прожил 31 секунду, поэтому на рейд не рассчитывай: лучше потерять пару выстрелов по боссу, чем умереть.</p></section>
<section><h2>Ротация</h2><p>Сверху то, что важнее. Готово несколько выстрелов сразу? Жми верхний.</p>{prio}</section>
<section><h2>Выслеживание</h2><p>Талант «Мастерское выслеживание» даёт +5% урона по существам того типа, который ты выслеживаешь. Он есть у тебя и у всех пяти топов. Одновременно работает только одно выслеживание, после смерти его нужно включить заново вместе с Aspect of the Hawk и Trueshot Aura.</p>{track}</section>
<section><h2>Бой по времени</h2>{table_fix(plan)}</section>
<section><h2>Что пить, когда и как</h2>{drink}
<p><b>Сколько взять.</b> На одну полную попытку: 3 руны, 2–3 зелья маны и 1 Frenzy. На вечер из пяти попыток около 15 рун, 12 зелий маны и 5 Frenzy. На коротких попытках уйдёт меньше.</p>
<p>В прошлый раз мана упала со 100% до 5% за 3:30, а зелий маны и рун не было ни одного. С более частой ротацией она кончится ещё раньше.</p></section>
<section><h2>Формы босса</h2><p>Первые формы выпадают в случайном порядке, у вас до Wild Form успели пройти четыре.</p>{forms}</section>
<section><h2>Как это выглядит у топов</h2><p>Каждая метка — одно применение, масштаб времени общий. Westpanda One ближе всего к вашему темпу и к твоей экипировке.</p>{lanes()}</section>
<section><h2>Другие боссы</h2><ul><li><b>Одна цель</b> (Ancient of Decay, Anara, Stillwind, Kathris): эта же ротация.</li><li><b>Council of Thorns и Onyxia:</b> {s(TRAP)}, сразу {s(VOLLEY)}, дальше {s(MULTI)} вместо Aimed. Повторять каждые 30 секунд.</li><li><b>Nythus:</b> {s(VOLLEY)} по каждой волне Crushing Bramble.</li><li><b>Sylvestris:</b> Serpent Sting на обе цели и {s(MULTI)}, здоровье у них общее.</li></ul><p>Разбор каждого боя: <a href="luna.html">Luna и Soul Walker</a>.</p></section>'''
    page("guide.html", "The Wild King: гайд для Luna", body, kind="guide")


table_fix = lambda t: t.replace('<table class="">', '<table class="plan">')
