"""Derive per-weapon label fallbacks for the three known RearCar 3.0 load orders.

Never edit a plugin or inventory. The output script only changes two HUD fields
when the game API reports an unresolved ammo reference for a known weapon.
"""
from collections import defaultdict
from hashlib import sha256
import re
from struct import unpack_from
import zlib

from build_overlay import crlf
from overlay_fixes import replace_once
from pack_check import masters, top_records

MAP_HASH = "9e7a15d32f401bb0c7d4704a71ad35747e6315b9e85770745dc5cdc9db43d90d"
LIMIT = 16 * 1024 * 1024
KINDS = {b"WEAP", b"AMMO", b"FLST"}


def payload(stream, n, flags):
    if n > LIMIT:
        raise ValueError("Unexpected size of weapon or ammunition record")
    buf = stream.read(n)
    if len(buf) != n:
        raise ValueError("Truncated weapon or ammunition record")
    if flags & 0x40000:
        if n < 5:
            raise ValueError("Invalid compressed record")
        expected, = unpack_from("<I", buf)
        if expected > LIMIT:
            raise ValueError("Oversized compressed record")
        decoder = zlib.decompressobj()
        try:
            buf = decoder.decompress(buf[4:], expected + 1)
        except zlib.error as exc:
            raise ValueError("Invalid record data") from exc
        if len(buf) != expected or not decoder.eof or decoder.unused_data:
            raise ValueError("Compressed record size mismatch")
    return buf


def read_fields(buf):
    """Read EditorID and raw NAM0. Preserve the plugin-local master byte."""
    offset, name, ammo = 0, "", 0
    while offset < len(buf):
        if offset + 6 > len(buf):
            raise ValueError("Short field header")
        key, length = unpack_from("<4sH", buf, offset)
        offset += 6
        if key == b"XXXX":
            if length != 4 or offset + 10 > len(buf):
                raise ValueError("Bad extended field")
            length, key = unpack_from("<I4s", buf, offset)
            offset += 10
        if offset + length > len(buf):
            raise ValueError("Short field payload")
        if key == b"EDID":
            name = buf[offset:offset+length].rstrip(b"\0").decode("ascii", "replace")
        if key == b"NAM0" and length == 4:
            ammo, = unpack_from("<I", buf, offset)
        offset += length
    return name, ammo


def resolve(form, local_order, indices):
    slot = form >> 24
    if slot >= len(local_order) or local_order[slot] not in indices:
        raise ValueError("Invalid local master slot in weapon data")
    return (indices[local_order[slot]] << 24) | (form & 0xffffff)


def mapping(layer, dirs, plugins):
    indices = {name.casefold(): i for i, name in enumerate(plugins)}
    names, kinds, weapons = {}, {}, {}
    for plugin in plugins:
        path = layer.original(dirs, plugin, allow_overwrite=True)
        order = (*masters(path), plugin.casefold())
        for kind, form, flags, size, stream in top_records(path, KINDS):
            resolved = resolve(form, order, indices)
            if flags & 0x20:
                names.pop(resolved, None)
                kinds.pop(resolved, None)
                weapons.pop(resolved, None)
                continue
            name, ammo = read_fields(payload(stream, size, flags))
            if name:
                names[resolved] = name
            kinds[resolved] = kind
            if kind == b"WEAP":
                weapons[resolved] = (ammo, resolve(ammo, order, indices) if ammo else 0)

    pairs = []
    for weapon, (raw, real) in weapons.items():
        if not raw or raw == real:
            continue
        source, target = names.get(weapon, ""), names.get(real, "")
        if (not all(re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*", s) for s in (source, target))
                or kinds.get(real) not in (b"AMMO", b"FLST")):
            raise ValueError("Unrecognized weapon or ammo fallback")
        pairs.append((source, target, kinds[real].decode("ascii")))
    canonical = "\n".join(sorted(" ".join(row) for row in pairs))
    if sha256(canonical.encode("ascii")).hexdigest() != MAP_HASH:
        raise ValueError("Check the winning ammo records or use --without-ui-fix")
    return pairs


def callback(pairs):
    # Keep generated condition lines short. Use EditorIDs, never a fixed load index.
    groups = defaultdict(list)
    for gun, target, _ in pairs:
        groups[target].append(gun)
    branches = []
    for target, guns in sorted(groups.items()):
        for i in range(0, len(guns), 4):
            test = " || ".join(f"(rGun == {s})" for s in sorted(guns)[i:i+4])
            branches.extend([("ElseIf" if branches else "If") + " Eval " + test,
                             "    rBase = " + target])
    branches.append("EndIf")
    return crlf(TEMPLATE.replace("@RESOLVE@", "\n        ".join(branches)).splitlines())


def total_slot(buf):
    # Use the same font, visibility gates and outline as the regular M.U.X.
    # text. Keep the original field in place for every other weapon.
    rows = buf.splitlines(keepends=True)
    segment = b"".join(rows[642:663])
    enabled = b'<and src="io()" trait="_Addon+Counter"/>'
    ordinary = replace_once(segment, enabled, enabled +
                            b'<and><copy src="io()" trait="_RCF+ShowTotal"/><eq>0</eq></and>')
    alternate = replace_once(segment, enabled, enabled + b'<and src="io()" trait="_RCF+ShowTotal"/>')
    alternate = replace_once(alternate, b'name="Total"', b'name="RCFTotal"')
    alternate = replace_once(alternate, b"_Script+WeaponTotal", b"_RCF+WeaponTotal")
    full = replace_once(buf, segment, ordinary + alternate)
    header = b'<menu name="HUDMainMenu">'
    return replace_once(full, header, header + b"\r\n    <_RCF+ShowTotal>0</_RCF+ShowTotal>"
                        b"\r\n    <_RCF+WeaponTotal>0</_RCF+WeaponTotal>")


# In 0.10.0, list selection uses the first available ammo in the weapon's
# list. Recheck possession, clip, and the M.U.X. reference before display.
TEMPLATE = r'''Begin Function {}
    If Eval (GetUIFloat "HUDMainMenu\_RCF+ShowTotal") == 1
        SetUIFloat "HUDMainMenu\_RCF+ShowTotal" 0
    EndIf
    Ref rAmmo = GetPlayerCurrentAmmo
    If Eval (rAmmo == 0) || (rAmmo != MUXSetup.rAmmo)
        Return
    EndIf
    Int iType = GetType rAmmo
    If Eval iType != 41
        Ref rGun = PlayerRef.GetEquippedObject 5
        Ref rBase
        @RESOLVE@
        If Eval rBase == 0
            Return
        EndIf
        If Eval (GetType rBase) == 85
            Int i = 0
            Int n = ListGetCount rBase
            rAmmo = 0
            While i < n
                Ref rItem = ListGetNthForm rBase i
                If Eval rItem && ((GetType rItem) == 41) && ((PlayerRef.GetItemCount rItem) > 0)
                    rAmmo = rItem
                    Break
                EndIf
                i += 1
            Loop
        Else
            rAmmo = rBase
        EndIf
        Int iTotal = 0
        If Eval rAmmo && ((GetType rAmmo) == 41)
            iTotal = PlayerRef.GetItemCount rAmmo
        EndIf
        If Eval iTotal <= 0
            SetUIStringAlt "HUDMainMenu\_RCF+WeaponTotal" "0"
            SetUIStringAlt "HUDMainMenu\_Script+WeaponAmmo" (GetUIString "HUDMainMenu\_empty")
            Return
        EndIf
        Int iReserve = Clamp (iTotal - (GetPlayerCurrentAmmoRounds)) 0 999
        SetUIStringAlt "HUDMainMenu\_RCF+WeaponTotal" "%g" iReserve
        SetUIFloat "HUDMainMenu\_RCF+ShowTotal" 1
    ElseIf Eval (GetUIString "HUDMainMenu\_Script+WeaponAmmo") != "%C"
        Return
    EndIf
    String_Var sName = GetAmmoName 1 rAmmo
    If Eval (sName == "<no name>") || (sName == "")
        sName = GetName rAmmo
    EndIf
    If Eval (sName != "<no name>") && (sName != "")
        SetUIStringAlt "HUDMainMenu\_Script+WeaponAmmo" (sName)
    EndIf
    Sv_Destruct sName
End'''
