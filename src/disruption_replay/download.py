"""Download the public source files and record their SHA 256 values.

Run: python -m disruption_replay.download
Files that already exist are kept, so a rerun uses the same inputs.
"""
import hashlib
import json
import time
import urllib.parse
import urllib.request

from .days import HUBS
from .ingest import RAW, ROOT

MONTHS = [(2026, 6), (2026, 7), (2026, 8), (2026, 9)]
AGENT = "Mozilla/5.0 (compatible; research-download)"
BTS = "https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{}_{}.zip"
FAA = "https://registry.faa.gov/database/ReleasableAircraft.zip"
IEM = "https://mesonet.agron.iastate.edu/cgi-bin/request/"
OPEN_METEO = "https://previous-runs-api.open-meteo.com/v1/forecast?"
OUTLOOK_FIELDS = ["weather_code", "precipitation", "cape", "wind_gusts_10m", "cloud_cover_low"]
# One extra day on each side covers local days that cross a UTC date.
START, END = "2026-05-31", "2026-10-02"


def sources():
    for y, m in MONTHS:
        yield f"bts/{y}_{m}.zip", BTS.format(y, m)
    yield "faa/registry.zip", FAA
    y1, m1, d1 = START.split("-")
    y2, m2, d2 = END.split("-")
    for hub, (icao, lat, lon) in HUBS.items():
        yield f"metar/{hub}.csv", IEM + "asos.py?" + urllib.parse.urlencode(
            [("station", hub), ("data", "wxcodes"), ("data", "vsby"), ("data", "gust"), ("data", "metar"),
             ("year1", y1), ("month1", int(m1)), ("day1", int(d1)), ("year2", y2), ("month2", int(m2)),
             ("day2", int(d2)), ("tz", "Etc/UTC"), ("format", "onlycomma"), ("missing", "empty"),
             ("report_type", 3), ("report_type", 4)])
        yield f"taf/{hub}.csv", IEM + "taf.py?" + urllib.parse.urlencode(
            {"station": icao, "sts": f"{START}T00:00Z", "ets": f"{END}T00:00Z", "fmt": "csv"})
        yield f"openmeteo/{hub}.json", OPEN_METEO + urllib.parse.urlencode(
            {"latitude": lat, "longitude": lon, "timezone": "GMT", "start_date": START, "end_date": END,
             "hourly": ",".join(f"{f}_previous_day1" for f in OUTLOOK_FIELDS)})


def fetch(url, path, tries=4):
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(request, timeout=240) as r:
                body = r.read()
            if len(body) < 1000:
                raise OSError(f"only {len(body)} bytes returned")
            path.write_bytes(body)
            return
        except OSError as error:
            print(f"  attempt {attempt + 1} failed: {error}", flush=True)
            time.sleep(10 * (attempt + 1))
    raise SystemExit(f"Could not download {path.name}")


def main():
    sums = {}
    for name, url in sources():
        path = RAW / name
        if not path.exists():
            print("downloading", name, flush=True)
            fetch(url, path)
        sums[name] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size, "url": url}
    (ROOT / "reports" / "checksums.json").write_text(json.dumps(sums, indent=2) + "\n")
    print(f"{len(sums)} files recorded in reports/checksums.json")


if __name__ == "__main__":
    main()
