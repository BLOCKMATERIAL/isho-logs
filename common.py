"""Общие пути и чтение json."""
import json, pathlib
HERE = pathlib.Path(__file__).parent
CACHE = HERE / "data" / "cache"; CACHE.mkdir(parents=True, exist_ok=True)
def jload(p): return json.loads(p.read_text(encoding="utf-8"))
def jsave(p, d, **k): p.write_text(json.dumps(d, ensure_ascii=False, **k), encoding="utf-8")
