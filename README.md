# train-arrival

Real-time subway arrival board for **Times Square–42 St** station, built with Python/Flask and the MTA's free GTFS-RT feeds.

![Lines covered: 1 2 3 · A C E · N Q R W · 7 · B D F M]

## Features

- Live arrivals for all lines serving the Times Square complex: **1/2/3, A/C/E, N/Q/R/W, 7, B/D/F/M**
- Grouped by line family and split into uptown/downtown directions
- Arrivals sorted by time — soonest train first across all lines in a group
- "Now" indicator for trains arriving within 60 seconds
- Auto-refreshes every 30 seconds with a countdown timer
- No API key required — uses the MTA's open GTFS-RT feeds

> **Note:** B/D/F/M trains stop at the adjacent **42 St–Bryant Park** station (one avenue east on 6th Ave), which is a separate GTFS station but connected via underground passage.

## Requirements

- Python 3.11+
- Dependencies listed in `requirements.txt`

## Setup

```bash
git clone https://github.com/m-dresser/train-arrival.git
cd train-arrival

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

python3 app.py
```

Then open http://localhost:5000.

The port can be overridden with the `PORT` environment variable.

## How it works

`app.py` fetches five MTA GTFS-RT protobuf feeds on each request (cached for 20 seconds to avoid hammering the API), filters for Times Square stop IDs, and returns JSON to the browser. The frontend polls `/api/arrivals` every 30 seconds and renders the board client-side.

| Feed | Lines | Times Square stop IDs |
|------|-------|-----------------------|
| `gtfs` | 1, 2, 3 | 127N / 127S |
| `gtfs-ace` | A, C, E | A27N / A27S |
| `gtfs-nqrw` | N, Q, R, W | R16N / R16S |
| `gtfs-7` | 7 (incl. 7X express) | 726N / 726S |
| `gtfs-bdfm` | B, D, F, M | D17N / D17S |

## Data source

MTA GTFS-RT open feeds — no account or API key required.
https://api.mta.info
