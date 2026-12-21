"""Derive loose files from the user's own 3.0 install. Nothing is edited in place."""
from hashlib import sha256

from build_overlay import FIXES

DIALOGUE = "RearCar NVForever DAD"
INTERFACE = "RearCar NVForever HUD"
SILE = "nvse/plugins/scripts/gr_SILE.txt"
LIGHT = "config/SILE.ini"
DAD = "NVSE/plugins/scripts/gr_DynamicAmbientDialogue.txt"
HANDLER = "NVSE/user_defined_functions/InfoHandlerUDF.gek"
HUD = "menus/main/hud_main_menu.xml"
GLOBALS = "menus/globals.xml"
TEMPLATE = "menus/prefabs/MUX/HUD_Template.xml"
OUTLINE = "menus/prefabs/VUI+/Image_Outline.xml"
COMPASS = "menus/prefabs/MUX/Templates/Compass.xml"

# Include dependencies which should win unchanged. Never generate a patched file
# for them. Extra files under MO2 overwrite/ take precedence over every mod.
SOURCES = {
    SILE: "e230e2ad98affdc208326c2d3eb3843a3ac2dfd799053018573ff20c2bacde6c",
    LIGHT: "62044cbef0279b43e1a02aff4189ee958065b3119353a901c5e5e4f5f09692f5",
    DAD: "4cf0896ddfef1fbf3b19757d74c3013b9e19f5d241e252d8a6638773cb3c5fa7",
    HANDLER: "1c84b087bf9729cf0c9da4476a21a7d8b2deb7a33f1e0431f6aad204b2637f7d",
    HUD: "7be7b0e0ccff31c4bc87651361a54b6eef46660302eaad3a226ab09b612cbf30",
    GLOBALS: "7aee4358c39876c4362aa767950a9502a894a01a53316f961dff00ab09056323",
    TEMPLATE: "79d2ee73d9bcc3e51bb74be427cb1088879ac88d8c8343d35e33791cbf314d3e",
    OUTLINE: "990730b18e742c6b79de636ad6ae9dd2da1459787d71c00143fb09943798410b",
    COMPASS: "07139a8e9f1a0c40e1841e5db94beb28f2ec6fa6016017c57c17679800c09181",
}

# The unfiltered JIP handler receives a topic. Use an INFO form list to
# preserve the argument type. ListGetCount returns 0 for a clone on 0.10.0.
# Probe the ends with ListGetNthForm and fall back to the installed line.
FAST = """\tInt iRCFDADSize = Ar_Size aTopicInfos
\tInt iRCFDADBound = 0
\tRef rRCFDADList = TempCloneForm EmptyFormList 1
\tIf Eval (iRCFDADSize > 0) && rRCFDADList && (IsClonedForm rRCFDADList)
\t\tListClear rRCFDADList
\t\tInt iRCFDADAdd = ListAddArray rRCFDADList aTopicInfos 0
\t\tInt iRCFDADLast = iRCFDADSize - 1
\t\tRef rRCFFirst = ListGetNthForm rRCFDADList 0
\t\tRef rRCFLast = ListGetNthForm rRCFDADList iRCFDADLast
\t\tRef rRCFPast = ListGetNthForm rRCFDADList iRCFDADSize
\t\tIf Eval iRCFDADAdd && (rRCFFirst == aTopicInfos[0]) && (rRCFLast == aTopicInfos[iRCFDADLast]) && (rRCFPast == 0)
\t\t\tiRCFDADBound = SetOnDialogTopicEventHandler rTestUDF 1 rRCFDADList
\t\tEndIf
\tEndIf
\tIf Eval iRCFDADBound == 0
\t\tPrintC "RCF: DAD legacy registration fallback"
{original}
\tElse
\t\tPrintC "RCF: DAD INFO filter registered"
\tEndIf"""

# Each ordinary tick has a non-wrapping 90-degree window beginning at _GTE.
# The separate Compass_Alt template already handles north (360 -> 0).
TICK = """\t<visible>
\t\t<copy src="io()" trait="_Script+Angle"/>
\t\t<gte src="me()" trait="_GTE"/>
\t\t<and>
\t\t\t<copy src="io()" trait="_Script+Angle"/>
\t\t\t<sub src="me()" trait="_GTE"/>
\t\t\t<lte>90</lte>
\t\t</and>
\t</visible>
"""

EDIT = {
    HUD: [(46, b"</_range>", b"</_Unarmed>"), (1365, b"</visible_>", b"</_visible>")],
    GLOBALS: [(69, b"</_VUI+ScreenHeight>", b"</_VUI+ScreenRatio>")],
    TEMPLATE: [(126, b"Image_Outline.dds", b"Image_Outline.xml")],
}


def replace_once(content, before, after):
    if content.count(before) != 1:
        raise ValueError(f"Expected a single occurrence of {before!r}")
    return content.replace(before, after)


def patch(name, src):
    if sha256(src).hexdigest() != SOURCES[name]:
        raise ValueError(f"Unrecognized source for {name}. Check pack version and priority.")
    if name == SILE:
        return replace_once(src, b"GetCellFlag rCell 0 == ||", b"(GetCellFlag rCell 0) == 0 ||")
    if name == LIGHT:
        for key in (b"fRadiusMult", b"fFadeMult"):
            src = replace_once(src, key + b" = 0", key + b" = 1.0")
        return src
    if name == DAD:
        line, = [x for x in src.splitlines() if b"SetOnDialogTopicEventHandler" in x]
        block = FAST.replace("{original}", "\t\t" + line.decode("ascii").strip())
        return replace_once(src, line, block.replace("\n", "\r\n").encode("ascii"))
    if name == COMPASS:
        return TICK.replace("\n", "\r\n").encode("ascii") + src
    if name in EDIT:
        lines = src.splitlines(keepends=True)
        for n, old, new in EDIT[name]:
            lines[n-1] = replace_once(lines[n-1], old, new)
        return b"".join(lines)
    return src


def layout(dad=True, ui=True):
    targets = {}
    if ui:
        targets.update({path: INTERFACE for path in EDIT})
        targets[COMPASS] = INTERFACE
        targets[OUTLINE] = None
    if dad:
        targets[DAD] = DIALOGUE
        targets[HANDLER] = None
    targets[LIGHT], targets[SILE] = FIXES
    return targets
