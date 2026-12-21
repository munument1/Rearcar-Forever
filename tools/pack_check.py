"""Read the FNV TES4 header only. Resolve loose plugins in MO2 priority order."""
from functools import lru_cache
from struct import unpack_from


def masters(path):
    with path.open("rb") as stream:
        header = stream.read(24)
        if len(header) != 24 or header[:4] != b"TES4":
            raise ValueError(f"Bad TES4 header in {path.name}")
        size, flags = unpack_from("<II", header, 4)
        if size > 16 * 1024 * 1024 or flags & 0x40000:
            raise ValueError(f"Unsupported TES4 header in {path.name}")
        buf = stream.read(size)
    if len(buf) != size or size < 6 or buf[:4] != b"HEDR":
        raise ValueError(f"Truncated or invalid TES4 record in {path.name}")
    i = 0
    out = []
    while i < size:
        if i + 6 > size:
            raise ValueError(f"Incomplete subrecord in {path.name}")
        tag, n = unpack_from("<4sH", buf, i)
        i += 6
        if tag == b"XXXX":
            if n != 4 or i + 10 > size:
                raise ValueError(f"Invalid XXXX in {path.name}")
            n, tag = unpack_from("<I4s", buf, i)
            i += 10
        if i + n > size:
            raise ValueError(f"Subrecord too long in {path.name}")
        if tag == b"MAST":
            value = buf[i:i+n].rstrip(b"\0")
            try:
                out.append(value.decode("utf8").casefold())
            except UnicodeDecodeError:
                out.append(value.decode("cp1252").casefold())
        i += n
    return tuple(out)


def top_records(path, wanted):
    """Yield flat TES4 records with a stream positioned at the payload.

    Consumers may read up to size bytes before advancing. WEAP, AMMO, and
    FLST are top-level groups. Do not use this for nested world/cell records.
    """
    size = path.stat().st_size
    with path.open("rb") as stream:
        end = 0
        while (start := stream.tell()) < size:
            header = stream.read(24)
            if len(header) != 24:
                raise ValueError(f"Truncated header in {path.name}")
            sig, n, flags, fid = unpack_from("<4sIII", header)
            group = sig == b"GRUP"
            stop = start + n + (0 if group else 24)
            if stop < start + 24 or stop > size or (start < end and stop > end):
                raise ValueError(f"Invalid record bounds in {path.name}")
            if group and header[8:12] in wanted:
                end = stop
                continue
            if sig in wanted:
                yield sig, fid, flags, n, stream
            stream.seek(stop)


class Pack:
    def __init__(self, pack, data):
        self.mods = pack / "mods"
        self.overwrite = pack / "overwrite"
        self.data = data
        self._plugins = lru_cache(maxsize=None)(self._scan)
        self._masters = lru_cache(maxsize=None)(masters)

    @staticmethod
    def _scan(directory):
        return {p.name.casefold(): p for p in directory.iterdir()
                if p.suffix.lower() in (".esp", ".esm", ".esl") and p.is_file()}

    def inspect(self, mods, plugins):
        # Top line wins for enabled mods. *DLC rows refer to the game Data folder.
        dirs = [self.mods / row[1:] for row in mods if row.startswith("+")]
        missing = [d.name for d in dirs if not d.is_dir()]
        if missing:
            raise ValueError(f"{len(missing)} missing mod folders including {missing[:4]}")
        if self.overwrite.is_dir():
            dirs.insert(0, self.overwrite)
        dirs.append(self.data)
        found = {}
        for folder in reversed(dirs):
            found.update(self._plugins(folder))
        seen = set()
        count = 0
        for filename in plugins:
            key = filename.casefold()
            if key not in found:
                raise ValueError(f"Missing active plugin {filename}")
            required = self._masters(found[key])
            late = set(required) - seen
            if late:
                raise ValueError(f"{filename} has missing or late masters {sorted(late)}")
            if key == "mynavmeshcompatibilitypatch.esm" and "mtb.esm" not in required:
                raise ValueError("Unexpected navmesh patch. Check the pack version.")
            seen.add(key)
            count += len(required)
        return dirs, count

    def original(self, dirs, rel, allow_overwrite=False):
        if not allow_overwrite and (self.overwrite / rel).exists():
            raise ValueError(f"MO2 overwrite shadows {rel}")
        key = str(rel).casefold()
        plugin = ("/" not in key and "\\" not in key
                  and key.endswith((".esp", ".esm", ".esl")))
        for folder in dirs:
            if plugin:
                match = self._plugins(folder).get(key)
                if match is not None:
                    return match
                continue
            candidate = folder / rel
            if candidate.is_file():
                return candidate
        raise ValueError(f"No enabled source for {rel}")
