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
PACK_FIELDS = ("script_errors", "q_src", "compile_warn", "ui_warn", "uio_rows",
               "anim_warn", "anim_entries", "menu_ms", "idle_variety_ms", "tnw_preload_ms",
               "ammo_callback", "truck_callback", "truck_enter", "truck_exit_gs",
               "fuel_warning", "controls_restored", "missing_texture", "cpi_invalid",
               "gps_open", "gps_choice_gs", "ttw_choice_dc", "pilot_findings",
               "pilot_steps", "pilot_failed", "pilot_soft_locks", "first_render_gap_ms",
               "ttw_birth_prompt", "ttw_birth_answer")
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


def count_pack(row, msg, result):
    # Count events, not unique scripts. A UIO row may include both a
    # successful application and an unmet condition for a different target.
    if msg.startswith("console: Script error:"):
        result["script_errors"] += 1
        if "unresolved name: q_SRC" in msg:
            result["q_src"] += 1
    if row.get("level") == "WARN":
        if msg == "script runner: compilation warning":
            result["compile_warn"] += 1
        if msg.startswith("ui:"):
            result["ui_warn"] += 1
            if msg.startswith("ui: uio\\"):
                result["uio_rows"] += 1
        if msg.startswith("AnimGroupOverride:"):
            result["anim_warn"] += 1
        if msg.startswith("texture not loaded:"):
            result["missing_texture"] += 1
    if match := re.match(r"AnimGroupOverride: (\d+) entries from ", msg):
        result["anim_entries"] = int(match[1])
    if msg.startswith("scripts: the start menu's MenuMode"):
        if match := re.search(r", in ([0-9]+(?:\.[0-9]+)?) s;", msg):
            result["menu_ms"] = int(Decimal(match[1]) * 1000)
        for field, name in (("idle_variety_ms", "IVScript"), ("tnw_preload_ms", "TNWQuestPreload")):
            match = re.search(r"\b" + name + r" \([^)]*\) in [^,]+? ([0-9]+(?:\.[0-9]+)?) ms", msg)
            if match:
                result[field] = int(Decimal(match[1]).to_integral_value())
    if msg.startswith("script runner: gr_rcf_muxammo.txt ran"):
        result["ammo_callback"] += 1
    if msg.startswith("script runner: gr_rcf_localtrip.txt ran"):
        result["truck_callback"] += 1
    if msg.startswith("script: message tdxTruckFailMsg "):
        result["fuel_warning"] += 1
    if (msg.startswith("console: Consistent Pipboy Icons: the ini file ")
            and msg.endswith(" is not formatted correctly")):
        result["cpi_invalid"] += 1
    if msg.startswith("script: message tdxTravelDisplayMenu "):
        result["gps_open"] += 1
    if msg == "script: menu 1001 (message tdxTravelDisplayMenu) answered (button 0)":
        result["gps_choice_gs"] += 1
    if msg == "script: menu 1001 (message TTWStartMessage) answered (button 0)":
        result["ttw_choice_dc"] += 1
    if msg.startswith("script: message CG00ChooseSexMessage "):
        result["ttw_birth_prompt"] += 1
    if re.fullmatch(r"script: menu 1001 \(message CG00ChooseSexMessage\) answered \(button [01]\)", msg):
        result["ttw_birth_answer"] += 1
    if msg.startswith("pilot: finding "):
        result["pilot_findings"] += 1
    if match := re.match(r"pilot: done: \d+ chain\(s\), (\d+) steps \((\d+) failed\), "
                         r"\d+ divergences, \d+ findings, (\d+) soft locks\b", msg):
        result["pilot_steps"], result["pilot_failed"], result["pilot_soft_locks"] = map(int, match.groups())
    if match := re.match(r"start: first render frame finished (\d+(?:\.\d+)?) s after frame 1 ended", msg):
        result["first_render_gap_ms"] = int(Decimal(match[1]) * 1000)
    if msg.startswith("player controls: all enabled"):
        result["controls_restored"] += 1
    if msg.startswith("script: ") and 'activated by 0x00000014: {"result":"teleported"' in msg:
        if "tdxTruckStartDorrREF " in msg:
            result["truck_enter"] += 1
        if re.search(r'0x[0-9A-Fa-f]{2}001479 activated', msg) and '"cell":"0x000DAEBB"' in msg:
            result["truck_exit_gs"] += 1


def summarize(stream, run, pack=False):
    result = dict.fromkeys(HEADER, 0)
    result.update(run=run, first_play_ms="", dad_ms="", read_compile_ms="",
                  dad_frame="", info_count="", max_recovery_ms="")
    if pack:
        result.update(dict.fromkeys(PACK_FIELDS, 0))
        result.update(anim_entries="", menu_ms="", idle_variety_ms="", tnw_preload_ms="")
        result.update(pilot_steps="", pilot_failed="", pilot_soft_locks="", first_render_gap_ms="")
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
        if pack:
            count_pack(row, msg, result)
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


def report(inputs, output, pack=False):
    rows = []
    for label, path in inputs:
        if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,15}", label):
            raise ValueError("Use a short uppercase test ID, such as A1")
        if any(r["run"] == label for r in rows):
            raise ValueError("Duplicate test ID")
        with path.open(encoding="utf-8-sig") as stream:
            rows.append(summarize(stream, label, pack=pack))
    writer = csv.DictWriter(output, HEADER + (PACK_FIELDS if pack else ()), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", help="A1=path/to/events-....jsonl")
    parser.add_argument("-o", "--output", type=Path, help="New CSV file, default stdout")
    parser.add_argument("--pack", action="store_true", help="Add pack HUD, startup and truck counters")
    args = parser.parse_args()
    try:
        inputs = [(s.partition("=")[0], Path(s.partition("=")[2])) for s in args.runs]
        if args.output:
            if args.output.suffix.lower() != ".csv":
                raise ValueError("Choose a new .csv file")
            from io import StringIO
            buf = StringIO()
            report(inputs, buf, pack=args.pack)
            with args.output.open("x", encoding="utf8", newline="") as f:
                f.write(buf.getvalue())
        else:
            report(inputs, sys.stdout, pack=args.pack)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
