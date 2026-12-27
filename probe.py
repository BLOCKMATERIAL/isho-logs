"""Доступ к Warcraft Logs API v2. Ключи в файле .env рядом (образец: .env.example)."""
import base64, json, os, sys, urllib.request, urllib.parse, urllib.error, pathlib

HERE = pathlib.Path(__file__).parent
HOST = os.environ.get("WCL_HOST", "forever")


def load_env():
    f = HERE / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip())
    cid, sec = os.environ.get("WCL_CLIENT_ID"), os.environ.get("WCL_CLIENT_SECRET")
    if not cid or not sec:
        sys.exit("Нет ключей: создай .env с WCL_CLIENT_ID и WCL_CLIENT_SECRET")
    return cid, sec


def token(cid, sec):
    req = urllib.request.Request(
        "https://www.warcraftlogs.com/oauth/token",
        data=urllib.parse.urlencode({"grant_type": "client_credentials"}).encode(),
        headers={"Authorization": "Basic " + base64.b64encode(f"{cid}:{sec}".encode()).decode()})
    return json.load(urllib.request.urlopen(req))["access_token"]


def gql(tok, query, variables=None):
    req = urllib.request.Request(
        f"https://{HOST}.warcraftlogs.com/api/v2/client",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "User-Agent": "wcl-top/0.1"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
