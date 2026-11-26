"""Minimal hourly snapshot collector for Helsinki-Vantaa (HEL) flights via Finavia API.

Uses only the Python standard library so GitHub Actions runs in ~3 seconds with zero pip installs.
Drops redundant multilingual labels, always-null columns, and constant fields at ingestion time.
"""

from __future__ import annotations

import gzip
import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_ENDPOINT = "https://apigw.finavia.fi/flights/public/v0/flights/all/HEL"
FINAVIA_NS = {"f": "http://www.finavia.fi/FlightsService.xsd"}

# Only retain fields with modeling or operational value.
KEEP_FIELDS = (
    "sdate",
    "fltnr",
    "acreg",
    "actype",
    "route_1",
    "route_2",
    "sdt",
    "est_d",
    "act_d",
    "ablk_d",
    "calls_1",
    "calls_2",
    "calls_3",
    "calls_4",
    "gate",
    "gate_prv",
    "park",
    "park_prv",
    "chkarea",
    "prm",
)
CODESHARE_FIELDS = tuple(f"cflight_{i}" for i in range(1, 7))


def fetch_raw_payload(endpoint: str, api_key: str) -> tuple[bytes, str]:
    req = urllib.request.Request(
        endpoint,
        headers={
            "app_key": api_key,
            "Accept": "application/json, application/xml;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        content_type = resp.headers.get("Content-Type", "")
        return resp.read(), content_type


def normalize_record(raw: dict[str, str | None], snapshot_ts: str, direction: str) -> dict:
    row: dict[str, str | int | None] = {
        "snapshot_ts": snapshot_ts,
        "direction": direction,
    }
    for field in KEEP_FIELDS:
        val = raw.get(field)
        row[field] = val.strip() if isinstance(val, str) and val.strip() else None

    row["codeshare_count"] = sum(
        1 for f in CODESHARE_FIELDS if isinstance(raw.get(f), str) and raw[f].strip()
    )
    return row


def parse_xml_flights(payload: bytes, snapshot_ts: str) -> list[dict]:
    root = ET.fromstring(payload)
    records: list[dict] = []

    for direction in ("dep", "arr"):
        section = root.find(f"f:{direction}", FINAVIA_NS)
        if section is None:
            continue
        body = section.find("f:body", FINAVIA_NS)
        if body is None:
            continue
        for flight in body.findall("f:flight", FINAVIA_NS):
            raw = {
                child.tag.split("}", 1)[-1]: child.text
                for child in flight
            }
            records.append(normalize_record(raw, snapshot_ts, direction))

    return records


def parse_json_flights(payload: bytes, snapshot_ts: str) -> list[dict]:
    data = json.loads(payload.decode("utf-8"))
    records: list[dict] = []

    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                records.append(
                    normalize_record(item, snapshot_ts, str(item.get("direction", "unknown")))
                )
    elif isinstance(data, dict):
        for direction in ("dep", "arr"):
            section = data.get(direction)
            flights = []
            if isinstance(section, list):
                flights = section
            elif isinstance(section, dict):
                flights = section.get("body", section.get("flights", []))
                if isinstance(flights, dict):
                    flights = flights.get("flight", [])
            for item in flights:
                if isinstance(item, dict):
                    records.append(normalize_record(item, snapshot_ts, direction))

    return records


def save_jsonl_gz(records: list[dict], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(output_path, "wt", encoding="utf-8") as f:
        for row in records:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> int:
    api_key = os.environ.get("FINAVIA_API_KEY", "").strip()
    if not api_key:
        print("ERROR: FINAVIA_API_KEY environment variable is not set.", file=sys.stderr)
        return 1

    endpoint = os.environ.get("FINAVIA_ENDPOINT", DEFAULT_ENDPOINT).strip()
    now = datetime.now(timezone.utc)
    snapshot_ts = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    payload, content_type = fetch_raw_payload(endpoint, api_key)
    stripped = payload.lstrip()

    if "json" in content_type.lower() or stripped.startswith((b"{", b"[")):
        records = parse_json_flights(payload, snapshot_ts)
    else:
        records = parse_xml_flights(payload, snapshot_ts)

    if not records:
        print("WARNING: No flight records parsed from API response.", file=sys.stderr)
        return 1

    repo_root = Path(__file__).resolve().parent.parent
    out_path = (
        repo_root
        / "data"
        / "raw"
        / now.strftime("%Y-%m-%d")
        / f"flights_{now.strftime('%H')}.jsonl.gz"
    )
    save_jsonl_gz(records, out_path)
    print(f"Saved {len(records)} flight records to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
