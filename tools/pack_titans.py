"""Omit one incompatible *request* in a private, same-priority copy of Titans."""
from hashlib import sha256
import stat

from pack_check import masters, top_records

MOD = "Titans of The New West"
FOLDER = "RearCar NVForever Titans"
MARKER = "config/TNW_OneHanded2HA/WeapUniqueA321PlasmaRifle.ini"
TITANS = MOD + ".esp"
FAFNIR = "FafnirUniqueTTWOverhaul.esp"
ACTIVE = {
    TITANS: "8f24881602c4e7345bbc22a8fe3deafc5c9e9cedfaf0c97bf45af58cfb47051b",
    FAFNIR: "ea3c0fd0ffb8788d37742500d85b85a25c5577a58c0561202e8e2440f8ede666",
}
BASE = "f31f5ad7a3e65d63c984162ffe61116693becd8635c96b174749bc967c0b0b0a"


def has_override(path):
    """Fail closed if a later plugin can change Fallout3.esm:06B539.

    Only record headers are needed. In a TES4 plugin the high byte of a
    FormID is local to that plugin's ordered master list, not the load order.
    """
    names = masters(path)
    if "fallout3.esm" not in names:
        return False
    target = (names.index("fallout3.esm") << 24) | 0x06B539
    return any(fid == target for _, fid, _, _, _ in top_records(path, {b"WEAP"}))


def validate(layer, dirs, plugins):
    src = layer.mods / MOD
    marker = src / MARKER
    if ([p / MARKER for p in dirs if (p / MARKER).exists()] != [marker]
            or not marker.is_file() or marker.stat().st_size != 0):
        raise ValueError("Expected only the original empty Titans A3-21 marker")
    if sha256((src / TITANS).read_bytes()).hexdigest() != BASE:
        raise ValueError("Unexpected Titans base plugin")
    for name, digest in ACTIVE.items():
        if (name not in plugins
                or sha256(layer.original(dirs, name).read_bytes()).hexdigest() != digest):
            raise ValueError(f"Unexpected winning plugin for {name}")
    for name in plugins[plugins.index(FAFNIR) + 1:]:
        if has_override(layer.original(dirs, name, allow_overwrite=True)):
            raise ValueError(f"Later A3-21 override in {name}. Recheck the weapon type.")
    return src


def private_copy(src):
    """Return file sources for streaming. No shared links or writes to the pack."""
    def walk(folder):
        for entry in folder.iterdir():
            st = entry.lstat()
            if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
                raise ValueError(f"Unexpected linked entry under {MOD}")
            if stat.S_ISDIR(st.st_mode):
                yield from walk(entry)
            elif not stat.S_ISREG(st.st_mode):
                raise ValueError(f"Unexpected non-file under {MOD}")
            elif entry != src / MARKER:
                yield f"mods/{FOLDER}/{entry.relative_to(src).as_posix()}", entry

    if src.is_symlink() or getattr(src.lstat(), "st_file_attributes", 0) & 0x400:
        raise ValueError(f"Unexpected linked mod folder for {MOD}")
    return dict(walk(src))


def replace_row(rows, dest):
    if rows.count("+" + MOD) != 1:
        raise ValueError("Expected exactly one active Titans entry")
    out = list(rows)
    out[out.index("+" + MOD)] = "+" + (dest / "mods" / FOLDER).as_posix()
    return out
