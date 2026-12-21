"""Synthetic files only. The real pack is not needed."""
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import build_overlay as build
import compare_runs
import overlay_fixes as fixes
from pack_check import masters, Pack
import play
import prepare_instance as instance


def plugin(*names):
    data = b"HEDR\x0c\0" + bytes(12)
    for name in names:
        value = name.encode() + b"\0"
        data += b"MAST" + struct.pack("<H", len(value)) + value
    return b"TES4" + struct.pack("<I", len(data)) + bytes(16) + data


class InstanceTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(prefix="리어카 시험 ")
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.pack = self.base / "원본"
        self.mods = self.pack / "mods"
        self.data = self.base / "game/Data"
        self.engine = self.base / "engine/nvforever.exe"
        self.dest = self.base / "시험 폴더"
        for d in [self.data, self.mods / "high", self.mods / "low", self.engine.parent]:
            d.mkdir(parents=True)
        self.engine.touch()
        (self.data / "FalloutNV.esm").write_bytes(plugin())
        self.layer = Pack(self.pack, self.data)

    def test_master_order_and_shadow(self):
        (self.mods / "low/second.esp").write_bytes(plugin("Unknown.esm"))
        top = self.mods / "high/second.esp"
        top.write_bytes(plugin("FalloutNV.esm"))
        plugins = ["FalloutNV.esm", "second.esp"]
        _, edges = self.layer.inspect(["+high", "+low"], plugins)
        self.assertEqual(edges, 1)
        for mods, names in [(["+low", "+high"], plugins), (["+high"], plugins[::-1]),
                            (["+missing"], plugins), (["+high"], plugins + ["missing.esp"])]:
            with self.assertRaises(ValueError):
                self.layer.inspect(mods, names)
        top.write_bytes(plugin("FalloutNV.esm")[:-1])
        with self.assertRaises(ValueError):
            masters(top)

    def test_patch_guards(self):
        self.assertRaises(ValueError, fixes.patch, fixes.HUD, b"unrecognized")
        self.assertRaises(ValueError, fixes.replace_once, b"aa", b"a", b"b")
        xml = [b"keep\r\n"] * 1365
        xml[45] = b"<_Unarmed></_range>\r\n"
        xml[1364] = b"<_visible></visible_>\r\n"
        raw = b"".join(xml)
        with patch.dict(fixes.SOURCES, {fixes.HUD: sha256(raw).hexdigest()}):
            result = fixes.patch(fixes.HUD, raw)
        self.assertEqual(result, raw.replace(b"</_range>", b"</_Unarmed>").replace(
            b"</visible_>", b"</_visible>"))
        line = b"\tMock SetOnDialogTopicEventHandler"
        with patch.dict(fixes.SOURCES, {fixes.DAD: sha256(line).hexdigest()}):
            fast = fixes.patch(fixes.DAD, line)
        self.assertEqual(fast.count(line), 1)
        self.assertIn(b"TempCloneForm EmptyFormList 1", fast)
        self.assertIn(b"iRCFDADBound == 0", fast)
        self.assertNotIn(b"{original}", fast)
        self.assertNotIn(fixes.DAD, fixes.layout(False, False))
        self.assertNotIn(fixes.HUD, fixes.layout(False, False))
        self.assertEqual(fixes.layout()[fixes.COMPASS], fixes.INTERFACE)
        template = b'<image name="Example" />\r\n'
        with patch.dict(fixes.SOURCES, {fixes.COMPASS: sha256(template).hexdigest()}):
            compass = fixes.patch(fixes.COMPASS, template)
        self.assertTrue(compass.endswith(template))
        self.assertIn(b"<lte>90</lte>", compass)
        self.assertNotIn(b"\n", compass.replace(b"\r\n", b""))

    def test_mcm_shape(self):
        rad = self.pack / "overwrite/config/RAD/RAD.cfg"
        rad.parent.mkdir(parents=True)
        dirs = [self.pack / "overwrite"]
        raw = b"\t".join([b"1"] * 8)
        rad.write_bytes(raw)
        self.assertRaises(ValueError, self.layer.original, dirs, "config/RAD/RAD.cfg")
        seeds = dict(instance.config_seeds(self.layer, dirs))
        self.assertEqual(seeds, {"NVForever-Local/Compat/mods/GameRoot/data/config/RAD/RAD.cfg": raw})
        for value in (b"1\t2", raw.replace(b"1", b"nan"), raw + b"\t0", b"0\n" + raw):
            rad.write_bytes(value)
            with self.assertRaises(ValueError):
                list(instance.config_seeds(self.layer, dirs))

    def test_no_collisions(self):
        for bad in (self.pack, self.pack / "out", self.data / "out"):
            with self.assertRaises((FileExistsError, ValueError)):
                instance.check_destination(bad, [self.pack, self.data])
        with self.assertRaises(FileNotFoundError):
            instance.prepare(self.pack, self.engine, self.data, self.dest)
        self.assertFalse(self.dest.exists())

    def test_isolated_launch(self):
        mojave = self.pack / "profiles/The RearCar Pack - Mojave"
        mojave.mkdir(parents=True)
        for name in build.LOCAL_INIS:
            (mojave / name).write_bytes(b"fixture")
        args = self.pack, self.engine, self.data, self.dest
        with patch.object(Pack, "inspect", return_value=([self.data], 0)), \
                patch.object(instance, "layout", return_value={fixes.LIGHT: build.FIXES[0]}), \
                patch.object(instance.pack_hud, "additions", return_value=[]), \
                patch.object(Pack, "original", return_value=self.data / "FalloutNV.esm"), \
                patch.object(instance, "patch", return_value=b"patched"):
            options = dict(titans=False, interact=False, weapons=False, truck=False, icons=False)
            instance.prepare(*args, check=True, **options)
            self.assertFalse(self.dest.exists())
            instance.prepare(*args, **options)
        homes = set()
        for i, label in enumerate(build.LABELS, 1):
            cmd, env = play.launch(self.dest, str(i))
            self.assertEqual(cmd[4], build.PREFIX + label)
            self.assertEqual(cmd[-2:], ["--play", "--menu"])
            optional, _ = play.launch(self.dest, str(i), no_general_subtitles=True)
            self.assertEqual(optional, cmd + ["--no-general-subtitles"])
            home = Path(env["NVFOREVER_HOME"])
            homes.add(home)
            self.assertTrue(home.is_relative_to(self.dest))
            ini = (home / "NVForever.ini").read_text(encoding="utf8")
            self.assertEqual("sCharGenQuest=001FFFF8" in ini, i == 3)
            self.assertEqual("sIntroMovie=" in ini, i == 3)
            self.assertIn("language=ko", ini)
            self.assertIn("menu-font=Sharp", ini)
        self.assertEqual(len(homes), 3)
        if os.name == "nt":
            for cmd in ("Start-RearCar.cmd", "Start-RearCar-DAD.cmd"):
                run = subprocess.run(
                    ["cmd.exe", "/d", "/c", cmd, "--check"], cwd=self.dest,
                    capture_output=True, stdin=subprocess.DEVNULL, timeout=30)
                self.assertEqual(run.returncode, 0, run.stderr[:200])
                for label in build.LABELS:
                    self.assertIn((build.PREFIX + label).encode("utf8"), run.stdout)
                self.assertIn(b"OK", run.stdout)
        (self.dest / "ModOrganizer.ini").write_bytes(b"changed")
        self.assertRaises(ValueError, play.launch, self.dest, "1")
        self.assertRaises(FileExistsError, instance.prepare, *args)
        self.assertEqual((self.dest / "ModOrganizer.ini").read_bytes(), b"changed")

    def test_summary(self):
        lines = [{"msg": "script runner: gr_dynamicambientdialogue.txt ran (game restart)"},
                 {"msg": "console: RCF: DAD INFO filter registered"},
                 {"msg": "console: iNumTIs: 69459", "frame": "private"},
                 {"msg": "save: wrote private", "state": "playing", "t": 4200},
                 {"msg": "console: iRCFCallbackType: 70", "t": 4300}, {"repeated": 3}]
        stream = StringIO("\n".join(map(json.dumps, lines)))
        r = compare_runs.summarize(stream, "T1")
        self.assertEqual((r["first_play_ms"], r["dad_runs"], r["dad_ms"]), (4200, 1, ""))
        self.assertEqual((r["list_bound"], r["info_count"], r["info_callbacks"]), (1, 69459, 1))
        self.assertNotIn("private", str(r))
        self.assertRaises(ValueError, compare_runs.report, [("=bad", self.data)], StringIO())

    def test_frame_zero_and_multiple_recoveries(self):
        rows = [
            {"msg": "script runner: gr_dynamicambientdialogue.txt took 34178 ms "
                    "(5 ms to read and compile)", "frame": 0},
            {"msg": "stall: frames again after 52.2 s without one"},
            {"msg": "stall: frames again after 1.0 s without one"},
            {"msg": "console: RCF: DAD legacy registration fallback"},
        ]
        result = compare_runs.summarize(StringIO("\n".join(map(json.dumps, rows))), "T2")
        self.assertEqual((result["dad_ms"], result["read_compile_ms"], result["dad_frame"]),
                         (34178, 5, 0))
        self.assertEqual((result["max_recovery_ms"], result["fallback"]), (52200, 1))


if __name__ == "__main__":
    unittest.main()
