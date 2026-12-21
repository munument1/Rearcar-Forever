"""Byte-preserving, version-limited corrections for the active MO2 files."""
from hashlib import sha256
from struct import unpack_from

import pack_ammo
from build_overlay import crlf
from overlay_fixes import INTERFACE, replace_once

CPI = "NVSE/plugins/scripts/gr_CPI.txt"
ICON_DIR = "config/ConsistentPipboyIcons"
CPI_HASH = "cbb5df383f760f229dce3e7dc6101b596dc98c5f6b804d4b478b40bc45c76e1f"
ICON_SET = "6bb75a61919d4223f2c0153538ba63481a95775e8c4d9cc5aea974496d8aee6c"

EFOV = "menus/prefabs/efov/efovscope.xml"
JHM = "menus/prefabs/jhm/jhm.xml"
JLM = "menus/prefabs/jlm/jlm.xml"
RAD = "menus/prefabs/rad/rad.xml"
S6S = "menus/prefabs/s6s/s6s.xml"
XLR = "menus/prefabs/xlrqt/xlrqt.xml"
STATS = "menus/main/stats_menu.xml"
MUX = "M.U.X. Series - Interface Overhaul.esp"
RAD_FOLDER = "RearCar NVForever RAD UI"
MISC = "Fallout - Misc.bsa"
CARAVAN = "menus/caravan_builddeck_menu.xml"
QUEST = "menus/generic/quest_added.xml"
MAIN = "menus/options/main_menu.xml"
HASHES = {
    EFOV: "1316468b0be461875d665bc986b01714472d91c20d2b5283dbff5b2c762227f1",
    JHM: "cbfc714be68f9d456d11f495fb40e5f27ebe3f6004be5b7e4ed4dab2938afbc1",
    JLM: "78b6830f0ace1183e4cfd440e6c79e3fae0d2b8d780d14999671f1d63e52b894",
    RAD: "10b680331c9f992767aa861674a643c27e632e795aadd146601f9cbcb8aaad1b",
    S6S: "42f5eaef2c913d0e930e1b2362115ace42d31103abb0bf4749d529738090e1f2",
    XLR: "303d53653b39172d97a1244dc275c8092fb383ff431a87fde3b21224ea9d4362",
    STATS: "1909540e8f7f77a61533826f5ce44f2ae2967cb275450f781c1644f822099736",
    MUX: "4fbd44bbbc27ebd365449210bdf7f36ca2db9abbbc3ea084321ba0d8e3815306",
    MISC: "ad6c9d19bc50fbde7b9db6345e8193512454bff0592e3b100e21990368f0cb77",
    CARAVAN: "7d2a49464980040250e3ddabfeb2fe2010c568b41479096d480fd60a25a0b84b",
    QUEST: "2596ffb9a588fd941dcac86ffb5f9808dfa4400826dea17e62e99cd9a883c8c5",
    MAIN: "2d9f42d3fdbe75e45235e4d971180940a3beaa662858d40288b68e1d2146fce9",
}

# Target the last opener on a line where the closing slash is missing.
EDITS = {
    EFOV: [(17, b"<y>", b"</y>"), (35, b"<y>", b"</y>")],
    JHM: [(21, b"<_JHMOffsetBase>", b"</_JHMOffsetBase>"),
          (126, b"</_JHMOffset>", b"</_JHMOffsetBase>"),
          (324, b"</_JHMOffset>", b"</_JHMOffsetBase>")],
    JLM: [(72+i, f"</_JLMInteract{i}>".encode(), f"</_JLMAction{i}>".encode())
          for i in (1, 2, 3)],
    RAD: [(16, b"<_RADHardcore>", b"</_RADHardcore>")],
    S6S: [(4, b"<_idedie>", b"</_idedie>")],
    XLR: [(101, b"<brightness>", b"</alpha>\r\n\t\t<brightness>")],
    STATS: [(134, b"<_Value> <_Value>", b"<_Value>"),
            (134, b"</_Value> </_Value>", b"</_Value>")],
}


ARCHIVED = {
    # The previous scrollbar is already commented out. Its stray closer is not.
    CARAVAN: [(388, b"</hotrect>", b"")],
    QUEST: [(158, b"</rect>", b"</hotrect>"), (183, b"</rect>", b"</hotrect>")],
    MAIN: [(266, b"</rect>", b"</hotrect>")],
}


def icon_seeds(layer, dirs, label):
    """GetFiles sees the MO2 winners, but ReadArrayFromFile reads GameRoot."""
    if sha256(layer.original(dirs, CPI).read_bytes()).hexdigest() != CPI_HASH:
        raise ValueError("Unknown CPI reader. Check the framework or use --without-icon-fix")
    sources = {}
    for directory in dirs:
        for item in (directory / ICON_DIR).glob("*"):
            if item.is_file():
                sources.setdefault(item.name.casefold(), item)
    files = {}
    for name, path in sorted(sources.items()):
        if not name.endswith(".ini") or path.stat().st_size > 256 * 1024:
            raise ValueError(f"Unexpected CPI file: {name}")
        files[name] = path.read_bytes()
    manifest = "\n".join(f"{name} {sha256(buf).hexdigest()}" for name, buf in files.items())
    if sha256(manifest.encode("utf8")).hexdigest() != ICON_SET:
        raise ValueError("Check the active CPI tables or use --without-icon-fix")
    root = f"NVForever-Local/{label}/mods/GameRoot/data/{ICON_DIR}"
    return {f"{root}/{name}": buf for name, buf in files.items()}


def ttw_menus(layer, dirs):
    # Limited to the exact uncompressed version 104 BSA from the active TTW
    # mod. The retail game has a different archive with the same name.
    source = layer.original(dirs, MISC)
    if source.parent != layer.mods / "TTW 3.4" or source.stat().st_size != 3560977:
        raise ValueError("Expected the TTW 3.4 copy of Fallout - Misc.bsa")
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != HASHES[MISC]:
        raise ValueError("Unknown TTW archive. Recheck the three menu templates.")
    _, _, start, _, folders, files, _, name_bytes, _ = unpack_from("<4s8I", raw)
    cursor = start + 16 * folders
    entries = []
    for i in range(folders):
        count, = unpack_from("<I", raw, start + 16 * i + 8)
        end = cursor + 1 + raw[cursor]
        name = raw[cursor+1:end-1].decode("ascii").replace("\\", "/").lower()
        cursor = end
        for _ in range(count):
            size, pos = unpack_from("<II", raw, cursor + 8)
            entries.append((name, pos, size))
            cursor += 16
    names = raw[cursor:cursor+name_bytes].rstrip(b"\0").split(b"\0")
    if len(entries) != files or len(names) != files:
        raise ValueError("Invalid TTW archive index")
    result = {}
    for (directory, pos, size), leaf in zip(entries, names):
        path = directory + "/" + leaf.decode("ascii").lower()
        if path in ARCHIVED:
            if any((folder / path).exists() for folder in dirs):
                raise ValueError(f"New loose menu shadows {path}")
            result[path] = corrected(path, raw[pos:pos+size])
    if result.keys() != ARCHIVED.keys():
        raise ValueError("Missing TTW menu")
    return result


def corrected(name, data):
    if sha256(data).hexdigest() != HASHES[name]:
        raise ValueError(f"Unexpected revision or MO2 priority for {name}")
    if name == MUX:
        return data
    rows = data.splitlines(keepends=True)
    for number, old, new in (ARCHIVED[name] if name in ARCHIVED else EDITS[name]):
        before, sep, after = rows[number-1].rpartition(old)
        if not sep:
            raise ValueError(f"Unexpected tag at {name} line {number}")
        rows[number-1] = before + new + after
    return b"".join(rows)


def marker_layout(buf):
    # Only move the top compass. M.U.X. uses the inverted _MUX+PA switch
    # for the layout shifted down by 839 units.
    anchor = b'<rect name="MUX_Compass">'
    head, sep, rest = buf.partition(anchor)
    body, tile, end = rest.partition(b'<template name="MUX_Compass">')
    if not sep or not tile:
        raise ValueError("Unexpected M.U.X. compass")
    origin = b"<copy>40</copy>"
    body = replace_once(body, origin, origin +
                        b'<add><copy>62</copy><onlyif src="io" trait="_MUX+PA"/></add>')
    # The dynamically created markers are separate from the bearing ticks.
    # Their _x value is signed relative to the camera in degrees.
    template, close, tail = end.partition(b"</template>")
    if not close:
        raise ValueError("Missing M.U.X. marker template end")
    visible = (b'<visible><copy src="me()" trait="_x"/><gte>-45</gte>'
               b'<and><copy src="me()" trait="_x"/><lte>45</lte></and></visible>')
    template = replace_once(template, b"<_x>0</_x>", b"<_x>0</_x>" + visible)
    template = replace_once(template, b"<y>30</y>", b"<y>71</y>")
    return head + sep + body + tile + template + close + tail


# M.U.X. 8.2b can leave the literal %C for a resolved ammo type. A bad
# reference needs a separate, load-order-aware fallback in pack_ammo.
REGISTER = "NVSE/plugins/scripts/gr_rcf_muxammo.txt"
CALLBACK = "NVSE/user_defined_functions/RCF_MUXAmmo.gek"
REGISTER_SCRIPT = crlf(r'''Ref rRCFLabel = CompileScript "RCF_MUXAmmo.gek"
If Eval rRCFLabel
    SetGameMainLoopCallback rRCFLabel 1 3
EndIf'''.splitlines())


def additions(layer, dirs, label, plugins):
    if MUX not in plugins or ("RAD.esp" in plugins) != (label == "Compat"):
        raise ValueError(f"{label} needs the expected M.U.X. and RAD plugin selection")
    corrected(MUX, layer.original(dirs, MUX).read_bytes())
    for rel, result in ttw_menus(layer, dirs).items():
        yield INTERFACE, rel, result
    for rel in EDITS:
        if rel == RAD and label != "Compat":
            continue
        folder = RAD_FOLDER if rel == RAD else INTERFACE
        yield folder, rel, corrected(rel, layer.original(dirs, rel).read_bytes())
    pairs = pack_ammo.mapping(layer, dirs, plugins)
    for rel, content in ((REGISTER, REGISTER_SCRIPT), (CALLBACK, pack_ammo.callback(pairs))):
        if any((folder / rel).exists() for folder in dirs):
            raise ValueError(f"An existing script already uses {rel}")
        yield INTERFACE, rel, content
