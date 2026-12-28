# I SHO LOGS

https://blockmaterial.github.io/isho-logs/

Сайт с разбором логов Warcraft Logs двух статиков, WoW Forever. Это ИИ-анализ, в нём могут быть ошибки.

Готовые страницы лежат в `docs/`, у каждого рейда своя папка с датой. GitHub Pages публикует эту папку после каждого push.

## Добавить новый рейд

1. Положить ключи Warcraft Logs в `.env` (образец в `.env.example`).
2. `python add_raid.py <ссылка на отчёт Honoko> <ссылка на отчёт Downfall>`: скачает логи и создаст `raids/<дата>.json`. По каждому боссу берётся убийство, а если его нет, лучшая попытка.
3. По желанию дописать выводы в `raids/<дата>.json`: `verdict`, `up_h`, `up_d`. Поля `hv` и `hl` относятся к личному разделу Luna.
4. `python build_site.py <дата>`, затем commit и push.

Шпаргалка Luna на Barrow Deeps (`docs/barrow.html`) собирается отдельно: `python build_barrow.py`, данные в `barrow.json`.

Сырые логи (`data/logs/`) в git не хранятся: они большие, `add_raid.py` скачает их снова.
