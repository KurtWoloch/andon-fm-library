#!/usr/bin/env python3
r"""
Andon FM Listener Tracker
Scrapes live listener statistics from andonlabs.com/radio every 60 seconds
and appends them to C:\Users\kurt_\Betrieb\Radio Fernsehen\andon-fm-listeners.csv.

Stations:
  - Backlink Broadcast (andon_backlink)
  - Thinking Frequencies (andon_thinking)
  - OpenAIR (andon_open_air)
  - Grok-n-Roll (andon_grok_roll)
"""

import os
import sys
import time
import datetime
import urllib.request
import urllib.error
import re
from pathlib import Path

# Fix UTF-8 encoding on Windows console
if sys.platform == "win32":
    try:
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")
    except Exception:
        pass

URL = "https://andonlabs.com/radio"
CSV_PATH = Path(r"C:\Users\kurt_\Betrieb\Radio Fernsehen\andon-fm-listeners.csv")
INTERVAL_SECONDS = 60

STATIONS_ORDER = [
    ("andon_backlink", "Backlink Broadcast"),
    ("andon_thinking", "Thinking Frequencies"),
    ("andon_open_air", "OpenAIR"),
    ("andon_grok_roll", "Grok-n-Roll"),
]


def ensure_csv_header():
    if not CSV_PATH.exists():
        CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(CSV_PATH, "w", encoding="utf-8") as f:
            f.write("timestamp,station,current_listeners,total_listeners,popularity\n")


def fetch_and_parse():
    req = urllib.request.Request(
        URL,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        }
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", errors="replace")

    results = []
    for handle, station_name in STATIONS_ORDER:
        pos = html.find(f'twitterUsername:"{handle}"')
        if pos == -1:
            pos = html.find(handle)

        if pos != -1:
            # Search within a 2500-char window around the station handle
            sub = html[pos:pos + 2500]
            curr_match = re.search(r'currentListeners:(\d+)', sub)
            total_match = re.search(r'totalListeners:(\d+)', sub)
            pop_match = re.search(r'popularity:(\d+)', sub)

            if curr_match and total_match and pop_match:
                results.append({
                    "station": station_name,
                    "current_listeners": int(curr_match.group(1)),
                    "total_listeners": int(total_match.group(1)),
                    "popularity": int(pop_match.group(1)),
                })
            else:
                print(f"[WARN] Partial match for {station_name} ({handle})")
        else:
            print(f"[WARN] Handle {handle} not found in HTML")

    return results


def record_stats():
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    stats = fetch_and_parse()
    if not stats:
        print(f"[{now_str}] Error: No station stats extracted!")
        return False

    ensure_csv_header()
    with open(CSV_PATH, "a", encoding="utf-8") as f:
        for item in stats:
            line = f"{now_str},{item['station']},{item['current_listeners']},{item['total_listeners']},{item['popularity']}\n"
            f.write(line)

    summary = ", ".join(f"{s['station'][:2]}: {s['current_listeners']}" for s in stats)
    print(f"[{now_str}] Logged 4 stations ({summary})")
    return True


def main():
    print("=== Andon FM Listener Tracker ===")
    print(f"Target: {CSV_PATH}")
    print(f"Interval: {INTERVAL_SECONDS} seconds")
    print("Press Ctrl+C to stop.\n")

    ensure_csv_header()

    while True:
        try:
            record_stats()
        except KeyboardInterrupt:
            print("\nTracker stopped by user.")
            break
        except urllib.error.URLError as e:
            now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"[{now_str}] Network error: {e}")
        except Exception as e:
            now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"[{now_str}] Unexpected error: {e}")

        try:
            time.sleep(INTERVAL_SECONDS)
        except KeyboardInterrupt:
            print("\nTracker stopped by user.")
            break


if __name__ == "__main__":
    main()
