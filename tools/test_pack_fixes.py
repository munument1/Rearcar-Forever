"""The extra pack-side layers can be tested without any installed game resources."""
from hashlib import sha256
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pack_hud as hud
import pack_interact as interact
import pack_titans as titans
from overlay_fixes import INTERFACE
from pack_check import Pack
import play
import prepare_instance
from test_instance import plugin


def digest(data):
    return sha256(data).hexdigest()


def weap(master=1, local_id=0x06B539):
    return struct.pack("<4sIII8x", b"WEAP", 0, 0, (master << 24) | local_id)


def group(*records):
    body = b"".join(records)
    return struct.pack("<4sI4s12x", b"GRUP", 24 + len(body), b"WEAP") + body


class PackFixTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.pack = self.base / "pack"
        self.data = self.base / "data"
        self.layer = Pack(self.pack, self.data)
        self.high = self.layer.mods / "high"
        self.low = self.layer.mods / titans.MOD
        self.out = self.base / "output"
        self.dirs = [self.high, self.low, self.data]
        for folder in [*self.dirs, self.out]:
            folder.mkdir(parents=True)

    def put(self, target, data):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return target

    def test_icon_tables_follow_priority_and_stay_in_separate_homes(self):
        runner = self.put(self.low / hud.CPI, b"loader")
        source = self.put(self.high / hud.ICON_DIR / "One.INI", b"top")
        self.put(self.low / hud.ICON_DIR / "one.ini", b"lower")
        self.put(self.low / hud.ICON_DIR / "two.ini", b"second")
        index = f"one.ini {digest(b'top')}\ntwo.ini {digest(b'second')}".encode()
        with patch.object(hud, "CPI_HASH", digest(b"loader")), patch.object(hud, "ICON_SET", digest(index)):
            for label in ("Compat", "Lite", "TTW QA"):
                base = f"NVForever-Local/{label}/mods/GameRoot/data/{hud.ICON_DIR}"
                self.assertEqual(hud.icon_seeds(self.layer, self.dirs, label),
                                 {base + "/one.ini": b"top", base + "/two.ini": b"second"})
            source.write_bytes(b"changed")
            self.assertRaises(ValueError, hud.icon_seeds, self.layer, self.dirs, "Lite")
            source.write_bytes(b"top")
            runner.write_bytes(b"changed")
            self.assertRaises(ValueError, hud.icon_seeds, self.layer, self.dirs, "Compat")

    def test_late_weapon_override_is_local_to_masters(self):
        head = plugin("FalloutNV.esm", "Fallout3.esm")
        f = self.high / "late.esp"
        for content, expected in (
            (head + group(weap(0), weap(local_id=0x06B540)), False),
            (head + group(weap(0), weap()), True),
            (plugin("FalloutNV.esm") + group(weap()), False),
            (plugin("Fallout3.esm") + group(weap(0)), True),
        ):
            self.assertEqual(titans.has_override(self.put(f, content)), expected)
        for bad in (head + group(weap())[:-1], head + b"short",
                    head + b"GRUP" + bytes(20), head + group(b"one")):
            self.assertRaises(ValueError, titans.has_override, self.put(f, bad))

    def test_titans_must_have_a_single_empty_marker_and_known_winners(self):
        marker = self.put(self.low / titans.MARKER, b"")
        self.put(self.low / titans.TITANS, b"base")
        self.put(self.high / titans.TITANS, b"localized")
        self.put(self.high / titans.FAFNIR, b"version")
        late = self.put(self.high / "late.esp", plugin("Fallout3.esm"))
        files = [titans.TITANS, titans.FAFNIR, late.name]
        active = {name: digest((self.high / name).read_bytes()) for name in files[:2]}
        args = self.layer, self.dirs, files
        with patch.object(titans, "BASE", digest(b"base")), patch.dict(titans.ACTIVE, active):
            self.assertEqual(titans.validate(*args), self.low)
            late.write_bytes(plugin("Fallout3.esm") + group(weap(0)))
            self.assertRaisesRegex(ValueError, "Later A3", titans.validate, *args)
            late.write_bytes(plugin("Fallout3.esm"))
            marker.write_bytes(b"do not remove")
            self.assertRaises(ValueError, titans.validate, *args)
            marker.write_bytes(b"")
            self.put(self.high / titans.MARKER, b"")
            self.assertRaises(ValueError, titans.validate, *args)

    def test_filter_does_not_change_original_or_priority(self):
        src = self.put(self.low / titans.MARKER, b"")
        other = self.put(self.low / "config/other.ini", b"keep me")
        assets = titans.private_copy(self.low)
        self.assertEqual(list(assets.values()), [other])
        self.assertEqual(prepare_instance.read_item(other), b"keep me")
        self.assertEqual(src.read_bytes(), b"")
        rows = ["+before", "+" + titans.MOD, "+after"]
        updated = titans.replace_row(rows, self.out)
        self.assertEqual(updated[::2], rows[::2])
        self.assertEqual(rows[1], "+" + titans.MOD)
        self.assertEqual(updated[1], "+" + (self.out / "mods" / titans.FOLDER).as_posix())
        self.assertRaises(ValueError, titans.replace_row, rows + rows, self.out)

    def test_xml_edits_are_narrow_and_version_checked(self):
        for key, edits in (hud.EDITS | hud.ARCHIVED).items():
            with self.subTest(file=key):
                arr = [b"body\r\n"] * (max(n for n, _, _ in edits) + 1)
                for n, old, _ in edits:
                    arr[n-1] = arr[n-1].rstrip() + b" " + old + b"\r\n"
                raw = b"\xef\xbb\xbf" + b"".join(arr)
                with patch.dict(hud.HASHES, {key: digest(raw)}):
                    result = hud.corrected(key, raw)
                    self.assertTrue(result.startswith(b"\xef\xbb\xbf"))
                    self.assertTrue(result.endswith(b"body\r\n"))
                    self.assertNotIn(b"\n", result.replace(b"\r\n", b""))
                    self.assertNotEqual(result, raw)
                    for _, _, after in edits:
                        self.assertIn(after, result)
                    self.assertRaises(ValueError, hud.corrected, key, result)

    def test_rad_is_compat_only_and_scripts_do_not_shadow(self):
        for key in (hud.MUX, hud.RAD, hud.EFOV):
            self.put(self.high / key, b"input")
        with patch.object(hud, "EDITS", {hud.RAD: [], hud.EFOV: []}), \
                patch.object(hud, "ttw_menus", return_value={}), \
                patch.object(hud.pack_ammo, "mapping", return_value=[("Gun", "Ammo", "AMMO")]), \
                patch.object(hud, "corrected", return_value=b"fixed"):
            def files(label, plugins):
                return {(folder, rel): b for folder, rel, b in
                        hud.additions(self.layer, self.dirs, label, plugins)}
            result = files("Compat", [hud.MUX, "RAD.esp"])
            self.assertIn((hud.RAD_FOLDER, hud.RAD), result)
            for label in ("Lite", "TTW QA"):
                lite = files(label, [hud.MUX])
                self.assertNotIn((hud.RAD_FOLDER, hud.RAD), lite)
                self.assertIn(b'!= "%C"', lite[INTERFACE, hud.CALLBACK])
                self.assertIn(b"rAmmo != MUXSetup.rAmmo", lite[INTERFACE, hud.CALLBACK])
                self.assertRaises(ValueError, files, label, [hud.MUX, "RAD.esp"])
            self.put(self.low / hud.REGISTER, b"already used")
            self.assertRaises(ValueError, files, "Lite", [hud.MUX])

    def test_interact_does_not_bypass_combat_or_unknown_conditions(self):
        mod = self.layer.mods / interact.MOD
        rel = interact.EDID + "/MockWeapon/Add/Once/cnd.ini"
        src = self.put(mod / rel, b"original")
        self.put(self.high / interact.RUNNER, b"runner")
        def collect():
            return dict(interact.targets(self.layer, [self.high, mod]))
        with patch.object(interact, "RUNNER_HASH", digest(b"runner")), \
                patch.object(interact, "CONDITION_HASH", digest(b"original")), \
                patch.object(interact, "PATHS_HASH", digest(rel.casefold().encode())):
            self.assertIn(b"Player.IsInCombat == 0", collect()[f"mods/{interact.FOLDER}/{rel}"])
            self.assertEqual(src.read_bytes(), b"original")
            src.write_bytes(b"different")
            self.assertRaises(ValueError, collect)
            src.write_bytes(b"original")
            self.put(self.high / rel, b"original")
            self.assertRaises(ValueError, collect)

    def test_manifest_checks_omissions_and_assets(self):
        exe = self.put(self.base / "nvforever.exe", b"test")
        self.put(self.data / "FalloutNV.esm", b"test")
        self.put(self.out / "NVForever-Local/Compat/NVForever.ini", b"test")
        asset = self.put(self.out / "sample.nif", b"original")
        prefs = {"labels": ["Compat"], "prefix": "Profile ", "instance": str(self.out),
                 "data": str(self.data), "exe": str(exe), "pack": str(self.pack),
                 "files": {}, "assets": {"sample.nif": digest(b"original")},
                 "excluded": ["omitted.ini"]}
        self.put(self.out / "NVForever-Local/paths.json", json.dumps(prefs).encode())
        play.launch(self.out, "1", check_assets=True)
        asset.write_bytes(b"edited")
        self.assertRaises(ValueError, play.launch, self.out, "1", check_assets=True)
        self.put(self.out / "omitted.ini", b"")
        self.assertRaises(ValueError, play.launch, self.out, "1")


if __name__ == "__main__":
    unittest.main()
