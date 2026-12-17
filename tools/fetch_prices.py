"""Hämtar day-ahead-priser för alla elområden och sparar dem som data/<ZON>.json.

Körs av GitHub Actions (se .github/workflows/priser.yml). Webbappen läser filerna
från samma webbplats, så telefonen behöver inte prata med prissidorna direkt.

Format per fil:
  {"zone": "AT", "src": "Energy-Charts", "cur": "EUR", "updated": <ms>,
   "pts": [[start_ms, slut_ms, pris_i_minsta_enhet_per_kWh_exkl_moms], ...]}
"""
import json, os, sys, time, urllib.request, urllib.error, datetime as dt
from zoneinfo import ZoneInfo

ZONES = {
    "SE1": "se", "SE2": "se", "SE3": "se", "SE4": "se",
    "NO1": "no", "NO2": "no", "NO3": "no", "NO4": "no", "NO5": "no",
    "DK1": "dk", "DK2": "dk",
    "FI": "ec", "DE-LU": "ec", "NL": "ec", "BE": "ec", "AT": "ec", "FR": "ec", "ES": "ec",
}
CUR = {"se": "SEK", "no": "NOK", "dk": "DKK", "ec": "EUR"}
TZ = {"FI": "Europe/Helsinki"}
UA = {"User-Agent": "elpris-webapp (github.com/Kurtdolf/Elpris)"}
OUT = os.path.join(os.path.dirname(__file__), "..", "data")


def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tries - 1:
                wait = int(e.headers.get("Retry-After") or 40)
                print(f"  429, väntar {wait}s")
                time.sleep(min(wait, 90))
                continue
            raise


def iso(s):
    return int(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000)


def with_ends(pts, step_ms=0):
    pts.sort(key=lambda p: p[0])
    out = []
    for i, (t, p) in enumerate(pts):
        if step_ms:
            e = t + step_ms
        elif i + 1 < len(pts) and pts[i + 1][0] - t <= 3600000:
            e = pts[i + 1][0]
        else:
            e = t + (t - pts[i - 1][0] if i else 900000)
        out.append([t, e, round(p, 4)])
    return out


EXR = {}  # lokal valuta per EUR, per zon


def nordic(base, key, zone, days):
    pts = []
    for d in days:
        y, m, dd = d.split("-")
        try:
            for x in get(f"{base}/api/v1/prices/{y}/{m}-{dd}_{zone}.json", tries=1):
                pts.append([iso(x["time_start"]), iso(x["time_end"]), round(x[key] * 100, 4)])
                if x.get("EXR"):
                    EXR[zone] = x["EXR"]
        except urllib.error.HTTPError as e:
            if d == days[1]:
                raise
            print(f"  {d}: {e.code} (saknas, t.ex. morgondagen inte klar)")
    return pts


def src_se(z, days): return nordic("https://www.elprisetjustnu.se", "SEK_per_kWh", z, days)
def src_no(z, days): return nordic("https://www.hvakosterstrommen.no", "NOK_per_kWh", z, days)


def src_dk(z, days):
    end = (dt.date.fromisoformat(days[-1]) + dt.timedelta(days=1)).isoformat()
    flt = urllib.request.quote(json.dumps({"PriceArea": [z]}))
    j = get(f"https://api.energidataservice.dk/dataset/DayAheadPrices?start={days[0]}&end={end}&filter={flt}&sort=TimeUTC%20asc&limit=500")
    for r in j.get("records", []):
        if r.get("DayAheadPriceEUR") and r.get("DayAheadPriceDKK") and abs(r["DayAheadPriceEUR"]) > 1:
            EXR[z] = round(r["DayAheadPriceDKK"] / r["DayAheadPriceEUR"], 4)
    pts = [[iso(r["TimeUTC"] + ("" if r["TimeUTC"].endswith("Z") else "Z")), r["DayAheadPriceDKK"] / 10]
           for r in j.get("records", []) if r.get("DayAheadPriceDKK") is not None]
    return with_ends(pts)


def src_ec(z, days):
    try:
        j = get(f"https://api.energy-charts.info/v2/price?bzn={z}&start={days[0]}&end={days[-1]}")
    except urllib.error.HTTPError as e:
        print(f"  v2 gav {e.code}, provar v1")
        j = get(f"https://api.energy-charts.info/price?bzn={z}&start={days[0]}&end={days[-1]}")
    pts = []
    if isinstance(j.get("data"), list):
        for r in j["data"]:
            v = r.get("values", r.get("value"))
            if isinstance(v, dict):
                v = v.get("day_ahead_price", next((x for x in v.values() if isinstance(x, (int, float))), None))
            if isinstance(v, list):
                v = next((x for x in v if isinstance(x, (int, float))), None)
            if not isinstance(v, (int, float)):
                continue
            t = r.get("timestamp")
            t = (t * 1000 if t < 1e12 else t) if isinstance(t, (int, float)) else iso(t)
            pts.append([int(t), v / 10])
    elif isinstance(j.get("unix_seconds"), list):
        for s, v in zip(j["unix_seconds"], j.get("price", [])):
            if isinstance(v, (int, float)):
                pts.append([s * 1000, v / 10])
    if not pts:
        raise ValueError("inga priser i svaret: " + json.dumps(j)[:300])
    return with_ends(pts, (j.get("interval_minutes") or 0) * 60000)


SRC = {"se": ("Elpriset just nu.se", src_se), "no": ("hvakosterstrommen.no", src_no),
       "dk": ("Energi Data Service", src_dk), "ec": ("Energy-Charts", src_ec)}


def main():
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[1:]
    fails = 0
    last_ec = 0.0
    for z, kind in ZONES.items():
        if only and z not in only:
            continue
        tz = ZoneInfo(TZ.get(z, "Europe/Stockholm"))
        now = dt.datetime.now(tz)
        days = [(now.date() + dt.timedelta(days=k)).isoformat() for k in (-1, 0, 1)]  # igår, idag, imorgon
        name, fn = SRC[kind]
        print(f"{z} via {name}")
        try:
            if kind == "ec":  # Energy-Charts tillåter ca 2 anrop per minut
                wait = 32 - (time.time() - last_ec)
                if wait > 0:
                    time.sleep(wait)
                last_ec = time.time()
            pts = fn(z, days)
            if not pts:
                raise ValueError("tomt svar")
        except Exception as e:  # behåll förra filen om hämtningen misslyckas
            fails += 1
            print(f"  FEL: {e}")
            continue
        doc = {"zone": z, "src": name, "cur": CUR[kind], "updated": int(time.time() * 1000),
               "exr": EXR.get(z, 1 if kind == "ec" else None), "pts": pts}
        with open(os.path.join(OUT, f"{z}.json"), "w") as f:
            json.dump(doc, f, separators=(",", ":"))
        print(f"  {len(pts)} priser")
    print(f"klart, {fails} fel")


if __name__ == "__main__":
    main()
