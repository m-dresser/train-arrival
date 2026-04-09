import os
import time
from datetime import datetime
import requests
from flask import Flask, render_template, jsonify
from nyct_gtfs import NYCTFeed

app = Flask(__name__)

# Normalize variant route_ids to their canonical display name
ROUTE_ID_ALIASES = {
    "7X": "7",  # express 7 train uses same bullet
}

# MTA bullet colors
LINE_COLORS = {
    "1": "#EE352E", "2": "#EE352E", "3": "#EE352E",
    "A": "#0039A6", "C": "#0039A6", "E": "#0039A6",
    "N": "#FCCC0A", "Q": "#FCCC0A", "R": "#FCCC0A", "W": "#FCCC0A",
    "7": "#B933AD",
    "B": "#FF6319", "D": "#FF6319", "F": "#FF6319", "M": "#FF6319",
    "S": "#808183",
}

# Yellow lines need dark text
LINE_TEXT_COLORS = {
    "N": "#000000", "Q": "#000000", "R": "#000000", "W": "#000000",
}

# Feed specifiers understood by nyct-gtfs, plus the Times Square stop IDs they serve.
# B/D/F/M stop at adjacent 42 St-Bryant Park (stop D17).
FEEDS_CONFIG = [
    {"specifier": "1", "stop_ids": ["127N", "127S"]},
    {"specifier": "A", "stop_ids": ["A27N", "A27S"]},
    {"specifier": "N", "stop_ids": ["R16N", "R16S"]},
    {"specifier": "7", "stop_ids": ["726N", "726S"]},
    {"specifier": "B", "stop_ids": ["D17N", "D17S"]},
]

DIRECTION_LABELS = {
    "127N": "Uptown & The Bronx",
    "127S": "Downtown & Brooklyn",
    "A27N": "Uptown & The Bronx",
    "A27S": "Downtown & Brooklyn",
    "R16N": "Uptown",
    "R16S": "Downtown & Queens",
    "726N": "To Flushing–Main St",
    "726S": "To 34 St–Hudson Yards",
    "D17N": "Uptown & The Bronx",
    "D17S": "Downtown & Brooklyn",
}

# Simple in-memory cache
_cache: dict = {"data": None, "ts": 0.0}
CACHE_TTL = 20  # seconds


def _fetch_feed_bytes(url: str) -> bytes:
    """Fetch GTFS-RT protobuf bytes from the MTA open feed."""
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.content


def fetch_arrivals() -> dict:
    now_ts = time.time()
    if _cache["data"] is not None and (now_ts - _cache["ts"]) < CACHE_TTL:
        return _cache["data"]  # type: ignore[return-value]

    arrivals: list[dict] = []
    errors: list[str] = []
    # Feed returns naive datetimes in local Eastern time; compare against local now
    now = datetime.now()

    for config in FEEDS_CONFIG:
        specifier = config["specifier"]
        stop_ids: list[str] = config["stop_ids"]
        try:
            # Build feed object without auto-fetching so we can inject the API key
            feed = NYCTFeed(specifier, fetch_immediately=False)
            raw = _fetch_feed_bytes(feed._feed_url)
            feed.load_gtfs_bytes(raw)

            trips = feed.filter_trips(headed_for_stop_id=stop_ids)

            for trip in trips:
                for stu in trip.stop_time_updates:
                    if stu.stop_id not in stop_ids:
                        continue

                    arrival_time = stu.arrival or stu.departure
                    if arrival_time is None:
                        continue

                    # Strip tzinfo if present so comparison stays naive/naive
                    if arrival_time.tzinfo is not None:
                        arrival_time = arrival_time.replace(tzinfo=None)

                    seconds_away = (arrival_time - now).total_seconds()
                    minutes = int(seconds_away / 60)

                    if minutes < -1 or minutes > 60:
                        continue

                    arrivals.append({
                        "line": ROUTE_ID_ALIASES.get(trip.route_id, trip.route_id),
                        "stop_id": stu.stop_id,
                        "direction": DIRECTION_LABELS.get(stu.stop_id, stu.stop_id[-1]),
                        "direction_key": stu.stop_id[-1],  # "N" or "S"
                        "minutes": max(0, minutes),
                        "seconds": max(0, int(seconds_away)),
                    })

        except Exception as exc:
            msg = f"{specifier}: {exc}"
            errors.append(msg)
            print(f"[train-arrival] Error fetching feed {msg}")

    arrivals.sort(key=lambda x: (x["line"], x["direction_key"], x["minutes"]))

    result: dict = {
        "arrivals": arrivals,
        "errors": errors,
        "updated": datetime.now().isoformat(),
        "line_colors": LINE_COLORS,
        "line_text_colors": LINE_TEXT_COLORS,
    }
    _cache["data"] = result
    _cache["ts"] = now_ts
    return result


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/arrivals")
def api_arrivals():
    return jsonify(fetch_arrivals())


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, port=port)
