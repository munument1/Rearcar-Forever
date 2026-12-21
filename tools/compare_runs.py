"""Export one row of non-identifying NVForever counters per event log."""
import argparse
import csv
from decimal import Decimal
import json
from pathlib import Path
import re
import sys

from hitch_report import SCRIPT, RESUMED, WARNING, number

HEADER = ("run", "first_play_ms", "dad_runs", "dad_ms", "read_compile_ms", "dad_frame",
          "info_count", "list_bound", "fallback", "stall_warnings", "max_recovery_ms",
          "hud_tags", "globals_tag", "outline", "irnpc_invalid", "rad_invalid", "titans",
          "saved", "restored", "ttw_prompt", "info_callbacks", "other_callbacks", "errors")
MARKERS = {
    "dad_runs": "script runner: gr_dynamicambientdialogue.txt ran",
    "list_bound": "console: RCF: DAD INFO filter registered",
    "fallback": "console: RCF: DAD legacy registration fallback",
    "hud_tags": r"ui: menus\main\hud_main_menu.xml: line 46:",
    "globals_tag": r"ui: menus\globals.xml: line 69:",
    "outline": r"ui: include VUI+\Image_Outline.dds: not found",
    "irnpc_invalid": "console: Error: your IRNPC configuration file is invalid",
    "rad_invalid": "console: Error: your RAD configuration file is invalid",
    "titans": "console: Titans of The New West ERROR: WeapUniqueA321PlasmaRifle",
    "saved": "save: wrote ",
    "restored": "load: restored ",
    "ttw_prompt": "script: message TTWStartMessage",
}


def summarize(stream, run):
    result = dict.fromkeys(HEADER, 0)
    result.update(run=run, first_play_ms="", dad_ms="", read_compile_ms="",
                  dad_frame="", info_count="", max_recovery_ms="")
    seen = False
    for raw in stream:
        if not raw.strip():
            continue
        row = json.loads(raw)
        if not isinstance(row, dict):
            raise ValueError("Expected a JSON object")
        msg = row.get("msg")
        if not isinstance(msg, str):
            continue
        seen = True
        if result["first_play_ms"] == "" and row.get("state") == "playing":
            result["first_play_ms"] = number(row.get("t"))
        for field, prefix in MARKERS.items():
            if msg.startswith(prefix):
                result[field] += 1
        if match := SCRIPT.fullmatch(msg):
            # Record the longest call. A missing timing event must stay blank.
            if result["dad_ms"] == "" or int(match[1]) > result["dad_ms"]:
                result.update(dad_ms=int(match[1]), read_compile_ms=int(match[2]),
                              dad_frame=number(row.get("frame")))
        if match := re.fullmatch(r"console: iNumTIs: (\d+)", msg):
            result["info_count"] = int(match[1])
        if match := RESUMED.match(msg):
            value = int(Decimal(match[1]) * 1000)
            result["max_recovery_ms"] = max(value, result["max_recovery_ms"] or 0)
        if WARNING.match(msg):
            result["stall_warnings"] += 1
        if msg.startswith("console: iRCFCallbackType: "):
            result["info_callbacks" if msg.endswith(": 70") else "other_callbacks"] += 1
        if row.get("level") == "ERROR":
            result["errors"] += 1
    if not seen:
        raise ValueError("No events with messages")
    return result


def report(inputs, output):
    rows = []
    for label, path in inputs:
        if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,15}", label):
            raise ValueError("Use a short uppercase test ID, such as A1")
        if any(r["run"] == label for r in rows):
            raise ValueError("Duplicate test ID")
        with path.open(encoding="utf-8-sig") as stream:
            rows.append(summarize(stream, label))
    writer = csv.DictWriter(output, HEADER, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", help="A1=path/to/events-....jsonl")
    parser.add_argument("-o", "--output", type=Path, help="New CSV file, default stdout")
    args = parser.parse_args()
    try:
        inputs = [(s.partition("=")[0], Path(s.partition("=")[2])) for s in args.runs]
        if args.output:
            if args.output.suffix.lower() != ".csv":
                raise ValueError("Choose a new .csv file")
            from io import StringIO
            buf = StringIO()
            report(inputs, buf)
            with args.output.open("x", encoding="utf8", newline="") as f:
                f.write(buf.getvalue())
        else:
            report(inputs, sys.stdout)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
