"""Narrow kNVSE, True Minigun and optional weapon-list corrections."""
from hashlib import sha256
import json
import re

from build_overlay import crlf
from overlay_fixes import replace_once
from pack_titans import ACTIVE, FAFNIR, TITANS

FOLDER = "RearCar NVForever Weapons"
GROUPS = "meshes/AnimGroupOverride"
FAF_CONFIG = GROUPS + "/FAFNIR.json"
SCRIPTS = "NVSE/plugins/scripts/"
TMG = SCRIPTS + "ln_TrueMinigun.txt"
MILL = SCRIPTS + "gr_S6SPerksMillAndFriends.txt"
CFWR = SCRIPTS + "gr_S6SPerksCFWRPatch.txt"
SMMG = SCRIPTS + "gr_SMMGtoTNW.txt"
HASHES = {
    FAF_CONFIG: "36fbba095988a9e8bc420de23df91b9bb30c54213bc88d220cc19b85bcaa28ea",
    TMG: "fb0893a3a228bfc139165ce6a23d4ea14a8f70921b4ccb83ab44cfea9fa1f0a5",
    MILL: "85fde4bf0369815642f54cebf77b7b1b5e088951abda577fcb35c8ab7c3b4962",
    CFWR: "f39761667a830cf369e3bca8e861c14ded6490790b93319809b789c0369b1f4f",
    SMMG: "62547e655773c869dbc6f986b54b238969d8815ff30864ac37aed742764f4f4d",
}
ROWS = {MILL: 99, CFWR: 27, SMMG: 7}
ADD = re.compile(r"(\s*)ListAddForm\s+(\w+)\s+(\w+)\s*", re.I)


def corrected(name, buf):
    if sha256(buf).hexdigest() != HASHES[name]:
        raise ValueError(f"Unexpected weapon override for {name}")
    if name == FAF_CONFIG:
        result = replace_once(buf, b"},\r\n]", b"}\r\n]")
        entry, = json.loads(result)
        if entry["mod"] != FAFNIR or entry["form"] != ["01F502"] or entry["folder"] != "Hit_9mmSMG":
            raise ValueError("Check the active Fafnir animation group")
        return result
    if name == TMG:
        return replace_once(buf, b"(NVDLC04WeapSMMG WeapMinigun)", b"(GetWeapProj NVDLC04WeapSMMG)")

    # In this profile optional weapons may not exist at all. Look up the
    # EditorID at run time and keep the original target, order and guards.
    output = ["Ref rRCFItem"]
    count = 0
    for line in buf.decode("ascii").splitlines():
        match = ADD.fullmatch(line)
        if not match:
            output.append(line)
            continue
        indent, target, weapon = match.groups()
        output.extend([
            f'{indent}rRCFItem = EditorIDToFormID "{weapon}"',
            f"{indent}If Eval rRCFItem && (GetType rRCFItem == 40) && {target}",
            f"{indent}\tListAddForm {target} rRCFItem",
            f"{indent}EndIf",
        ])
        count += 1
    if count != ROWS[name]:
        raise ValueError(f"Unexpected ListAddForm syntax in {name}")
    return crlf(output)


def additions(layer, dirs, plugins):
    for plugin in (FAFNIR, TITANS, "LonesomeRoad.esm", "S6S Perks.esp"):
        if plugin not in plugins:
            raise ValueError(f"Weapon fixes require {plugin}")
    if sha256(layer.original(dirs, FAFNIR).read_bytes()).hexdigest() != ACTIVE[FAFNIR]:
        raise ValueError("Check the active Fafnir plugin before using its MAT-49 animation group")
    if not any(next((d / GROUPS / "Hit_9mmSMG/_1stPerson").glob("*.kf"), None) for d in dirs):
        raise ValueError("Hit_9mmSMG first-person animations are missing")
    for name in HASHES:
        yield f"mods/{FOLDER}/{name}", corrected(name, layer.original(dirs, name).read_bytes())
