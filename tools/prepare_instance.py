"""Build a separate Windows NVForever instance for an existing RearCar 3.0 pack."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import build_overlay as build
import pack_ammo
import pack_hud
import pack_interact
import pack_titans
import pack_truck
import pack_weapons
from overlay_fixes import HUD, layout, patch
from pack_check import Pack


def check_destination(dest, protected):
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(f"Use a new folder. Already exists: {dest}")
    if not dest.parent.is_dir():
        raise FileNotFoundError(f"Create the parent folder first: {dest.parent}")
    if any(dest.is_relative_to(base.resolve()) for base in protected):
        raise ValueError("Choose a folder outside the pack, game, engine and project.")


def settings(label, font):
    text = ["[Settings]", "language=ko", "menu-font=Sharp", "", "[General]"]
    if label == "TTW QA":
        text.extend(["sCharGenQuest=001FFFF8", "sIntroMovie="])
    if font and font.is_file():
        text.extend(["", "[Interface]", f"CjkFontPath={font}"])
    return build.crlf(text)


def config_seeds(layer, dirs):
    # The plugin checks the MO2 path but ReadArrayFromFile uses GameRoot.
    # Only initial settings are copied. Later MCM saves belong to this home.
    for name, count in (("IRNPC", 12), ("RAD", 8)):
        rel = f"config/{name}/{name}.cfg"
        if not any((folder / rel).is_file() for folder in dirs):
            continue
        src = layer.original(dirs, rel, allow_overwrite=True)
        if src.stat().st_size > 4096:
            raise ValueError(f"Unexpected size of {name}.cfg")
        raw = src.read_bytes()
        values = raw.rstrip(b"\r\n").split(b"\t")
        if (len(values) != count or b"\n" in raw.rstrip(b"\r\n")
                or not all(math.isfinite(float(v)) for v in values)):
            raise ValueError(f"{name}.cfg needs one row of {count} tab-separated numbers")
        yield f"NVForever-Local/Compat/mods/GameRoot/data/{rel}", raw


def read_item(item):
    # Keep at most one source asset in memory when making the local Titans copy.
    return item.read_bytes() if isinstance(item, Path) else item


def make_files(pack, exe, data, dest, dad=True, ui=True, seed=True, titans=True,
               interact=True, weapons=True, truck=True, icons=True):
    if exe.name.lower() != "nvforever.exe" or not exe.is_file():
        raise ValueError("Select the installed nvforever.exe")
    if not (data / "FalloutNV.esm").is_file():
        raise ValueError("Specify the game Data folder with FalloutNV.esm")
    mojave = pack / "profiles/The RearCar Pack - Mojave"
    content = {name: buf for name, buf in build.payload(mojave).items()
               if name.startswith(("mods/", "profiles/"))}
    layer = Pack(pack, data)
    plan = layout(dad, ui)
    common = list(dict.fromkeys(folder for folder in plan.values() if folder))
    excluded = []
    font = None
    if os.environ.get("LOCALAPPDATA"):
        font = Path(os.environ["LOCALAPPDATA"]) / "NVForever/NotoSansKR-Bold.ttf"
    if not font or not font.is_file():
        print("NotoSansKR-Bold.ttf was not found. Check Korean rendering after launch.")
    for label, rows, plugins in build.variants():
        # The first two relative mod entries are replaced by instance-local overrides.
        mods = rows[3:]
        active = plugins[1:]
        dirs, edges = layer.inspect(mods, active)
        names = common.copy()
        if interact:
            content.update(pack_interact.targets(layer, dirs))
            names.append(pack_interact.FOLDER)
        if weapons:
            content.update(pack_weapons.additions(layer, dirs, active))
            names.append(pack_weapons.FOLDER)
        if truck:
            content.update(pack_truck.additions(layer, dirs, active))
            names.append(pack_truck.FOLDER)
        if titans:
            base = pack_titans.validate(layer, dirs, active)
            if label == "Compat":
                content.update(pack_titans.private_copy(base))
                excluded.append(f"mods/{pack_titans.FOLDER}/{pack_titans.MARKER}")
            mods = pack_titans.replace_row(mods, dest)
        if ui:
            for folder, name, buf in pack_hud.additions(layer, dirs, label, active):
                key = f"mods/{folder}/{name}"
                if content.setdefault(key, buf) != buf:
                    raise ValueError(f"{label} needs a different version of {name}")
                if folder not in names:
                    names.append(folder)
        if icons:
            content.update(pack_hud.icon_seeds(layer, dirs, label))
        if label == "Compat" and seed:
            content.update(config_seeds(layer, dirs))
        for name, folder in plan.items():
            result = patch(name, layer.original(dirs, name).read_bytes())
            if name == HUD:
                result = pack_hud.marker_layout(pack_ammo.total_slot(result))
            if folder:
                content[f"mods/{folder}/{name}"] = result
        extra = ["+" + (dest / "mods" / folder).as_posix() for folder in names]
        content[f"profiles/{build.PREFIX}{label}/modlist.txt"] = build.crlf(
            [rows[0], *extra, *mods])
        content[f"NVForever-Local/{label}/NVForever.ini"] = settings(label, font)
        print(f"{label}: {len(plugins)-1} plugins, {edges} master entries checked")
    content["ModOrganizer.ini"] = build.crlf([
        "[General]", "gameName=New Vegas", "gamePath=" + data.parent.as_posix(),
        "selected_profile=" + build.PREFIX + build.LABELS[0], "[Settings]",
        "mod_directory=" + layer.mods.as_posix(),
        "overwrite_directory=" + layer.overwrite.as_posix(),
    ])
    content["play.py"] = Path(__file__).with_name("play.py").read_bytes()
    content["Start-RearCar.cmd"] = build.crlf([
        "@echo off", "setlocal DisableDelayedExpansion", 'pushd "%~dp0" || exit /b 1',
        'python -I -B -X utf8 "play.py" %*', 'set "rc=%errorlevel%"', "popd",
        'if not "%rc%"=="0" if "%~1"=="" pause', "exit /b %rc%",
    ])
    content["Start-RearCar-DAD.cmd"] = build.crlf([
        "@echo off", "setlocal DisableDelayedExpansion",
        'pushd "%~dp0" || exit /b 1',
        'call Start-RearCar.cmd --no-general-subtitles %*',
        'set "rc=%errorlevel%"', "popd",
        'if not "%rc%"=="0" if "%~1"=="" pause', "exit /b %rc%",
    ])
    # Hash local assets once during preparation. Full asset verification is
    # available via --check without forcing a long cold read on every launch.
    files, assets = {}, {}
    for name, item in content.items():
        if name.startswith("NVForever-Local/"):
            continue
        is_asset = isinstance(item, Path) and item.suffix.lower() in (".kf", ".wav", ".nif", ".dds")
        table = assets if is_asset else files
        table[name] = sha256(read_item(item)).hexdigest()
    prefs = {
        "labels": build.LABELS, "prefix": build.PREFIX, "pack": str(pack),
        "exe": str(exe), "data": str(data), "instance": str(dest),
        "dad": dad, "ui": ui, "titans": titans, "interact": interact,
        "weapons": weapons, "truck": truck, "icons": icons, "excluded": excluded,
        "files": files, "assets": assets,
    }
    content["NVForever-Local/paths.json"] = json.dumps(
        prefs, ensure_ascii=False, indent=2).encode("utf8")
    return content


def prepare(pack, exe, data, dest, dad=True, ui=True, check=False, seed=True,
            titans=True, interact=True, weapons=True, truck=True, icons=True):
    # Never replace an existing instance or merge into the user's install.
    pack, exe, data = (p.resolve(strict=True) for p in (pack, exe, data))
    dest = dest.parent.resolve(strict=True) / dest.name
    protected = (pack, data.parent, exe.parent, build.ROOT)
    check_destination(dest, protected)
    content = make_files(pack, exe, data, dest, dad, ui, seed, titans, interact, weapons, truck, icons)
    if check:
        print("Dry run complete. No files created.")
        return
    with TemporaryDirectory(prefix="rcf-", dir=dest.parent) as tmp:
        new = Path(tmp) / "instance"
        prefs = json.loads(content["NVForever-Local/paths.json"])
        expected = prefs["files"] | prefs["assets"]
        for name, buf in content.items():
            target = new / name
            target.parent.mkdir(parents=True, exist_ok=True)
            data_out = read_item(buf)
            if isinstance(buf, Path) and sha256(data_out).hexdigest() != expected[name]:
                raise ValueError(f"Source changed while preparing {name}")
            with target.open("xb") as stream:
                stream.write(data_out)
        check_destination(dest, protected)
        new.rename(dest)
    print(dest / "Start-RearCar.cmd")
    print("Private instance. Keep its paths, INIs, generated mods and saves local.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("pack", "exe", "data", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="Validate inputs without writing")
    parser.add_argument("--without-dad-fix", action="store_true", help="Use original DAD")
    parser.add_argument("--without-ui-fix", action="store_true", help="Use original UI")
    parser.add_argument("--without-titans-fix", action="store_true",
                        help="Use the original Titans folder with its A3-21 marker")
    parser.add_argument("--without-interact-fix", action="store_true",
                        help="Use original Hit B42 weapon pickup conditions")
    parser.add_argument("--without-weapon-fix", action="store_true",
                        help="Omit MAT-49 animation, True Minigun and optional weapon list fixes")
    parser.add_argument("--without-truck-fix", action="store_true",
                        help="Omit the Mobile Truck Base local travel timer correction")
    parser.add_argument("--without-config", action="store_true",
                        help="Do not initialize the two per-home MCM files in Compat")
    parser.add_argument("--without-icon-fix", action="store_true",
                        help="Do not initialize the local Consistent Pip-Boy Icons tables")
    args = parser.parse_args()
    try:
        prepare(args.pack, args.exe, args.data, args.output, check=args.check,
                dad=not args.without_dad_fix, ui=not args.without_ui_fix,
                seed=not args.without_config, titans=not args.without_titans_fix,
                interact=not args.without_interact_fix, weapons=not args.without_weapon_fix,
                truck=not args.without_truck_fix, icons=not args.without_icon_fix)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
