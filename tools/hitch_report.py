"""Extract three NVForever timing events. Never copy free text or file paths to CSV."""
import argparse
import csv
from decimal import Decimal
import json
from pathlib import Path
import re
import sys

HEADER = ("run", "line", "elapsed_ms", "frame", "state", "event", "duration_ms",
          "read_compile_ms")
SCRIPT = re.compile(r"script runner: gr_dynamicambientdialogue\.txt took (\d+) ms "
                    r"\((\d+) ms to read and compile\)", re.I)
WARNING = re.compile(r"stall: the main loop has drawn no frame for \d+(?:\.\d+)? s\b")
RESUMED = re.compile(r"stall: frames again after (\d+(?:\.\d+)?) s without one\b")
STATES = {"loading", "playing", "menu", "paused"}


def number(value):
    return value if type(value) is int and value >= 0 else ""


def extract(stream, run):
    found = False
    for line, raw in enumerate(stream, 1):
        if not raw.strip():
            continue
        try:
            row = json.loads(raw)
        except json.JSONDecodeError:
            raise ValueError(f"run {run}, line {line}: invalid JSON") from None
        if not isinstance(row, dict):
            raise ValueError(f"run {run}, line {line}: expected an event object")
        message = row.get("msg")
        if not isinstance(message, str):
            continue  # The logger also emits {"repeated": N}.
        duration = read = ""
        if match := SCRIPT.fullmatch(message):
            event = "DAD"
            duration, read = map(int, match.groups())
        elif WARNING.match(message):
            event = "warning"
        elif match := RESUMED.match(message):
            event = "resumed"
            duration = int(Decimal(match[1]) * 1000)
        else:
            continue
        state = row.get("state")
        state = state if isinstance(state, str) and state in STATES else ""
        found = True
        yield (run, line, number(row.get("t")), number(row.get("frame")),
               state, event, duration, read)
    if not found:
        yield (run, "", "", "", "", "no_match", "", "")


def report(paths, stream):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(HEADER)
    for run, path in enumerate(paths, 1):
        with path.open(encoding="utf-8-sig") as source:
            writer.writerows(extract(source, run))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path,
                        help="JSONL files or individual log folders, in run order")
    parser.add_argument("-o", "--output", type=Path, help="New CSV file, default stdout")
    args = parser.parse_args()
    paths = []
    for item in args.inputs:
        batch = sorted(item.glob("events-*.jsonl")) if item.is_dir() else [item]
        if not batch or any(p.suffix.lower() != ".jsonl" or not p.is_file() for p in batch):
            parser.error("Expected an events-*.jsonl file or a log folder containing one")
        paths.extend(batch)
    if len({p.resolve() for p in paths}) != len(paths):
        parser.error("Duplicate input")
    try:
        from io import StringIO
        buffer = StringIO()
        report(paths, buffer)
        if args.output:
            if args.output.suffix.lower() != ".csv":
                parser.error("Choose a new .csv file")
            with args.output.open("x", encoding="utf-8", newline="") as target:
                target.write(buffer.getvalue())
        else:
            sys.stdout.write(buffer.getvalue())
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
