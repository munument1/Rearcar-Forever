"""Offline regression tests. No game, real saves or MO2 installation required."""
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import build_overlay as build
from hitch_report import extract


class Snapshot(unittest.TestCase):
    def test_profiles(self):
        rows = list(build.variants())
        self.assertEqual([(label, sum(s.startswith("+") for s in mods), len(plugins)-1)
                          for label, mods, plugins in rows],
                         [("Compat", 885, 171), ("Lite", 881, 168), ("TTW QA", 879, 167)])
        for i, (_, mods, plugins) in enumerate(rows):
            for name in ("IRNPC.esp", "RAD.esp", "RAD-Fixed-TTW.esp"):
                self.assertEqual(name in plugins, i == 0)
            self.assertIn("+M.U.X. Series - Interface Overhaul 8.2b", mods)
            self.assertIn("-M.U.X. Interface Overhaul Fix And Tweaks", mods)
            if i:
                prev = rows[i - 1]
                self.assertEqual(sum(a != b for a, b in zip(prev[1], mods)), (4, 2)[i - 1])
                self.assertEqual([s for s in prev[2] if s in plugins], plugins)

    def test_zip(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            dest = folder / "local.zip"
            with self.assertRaises(FileNotFoundError):
                build.build(folder, dest)
            self.assertFalse(dest.exists())
            for item in build.LOCAL_INIS:
                (folder / item).write_bytes(b"[General]\r\n")
            (folder / "paths.json").write_bytes(b"not for shipping")
            build.build(folder, dest)
            with ZipFile(dest) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(len(z.namelist()), 34)
                self.assertFalse(any(x.endswith((".json", ".log", ".nvfsave", "SILE.ini",
                                                "gr_SILE.txt")) for x in z.namelist()))
                for name in build.LABELS:
                    base = "profiles/" + build.PREFIX + name + "/"
                    self.assertEqual(z.read(base + "plugins.txt"), z.read(base + "loadorder.txt"))
                    self.assertTrue(z.read(base + "modlist.txt").endswith(b"\r\n"))
            before = dest.read_bytes()
            with self.assertRaises(FileExistsError):
                build.build(folder, dest)
            self.assertEqual(dest.read_bytes(), before)

    def test_timings(self):
        events = [
            {"repeated": 3},
            {"msg": "stall: the main loop has drawn no frame for 10 s (after frame 2); private"},
            {"msg": "script runner: gr_dynamicambientdialogue.txt took 20460 ms (1 ms to read and compile)",
             "t": 36476, "frame": 2, "state": "loading", "where": "private"},
            {"msg": "stall: frames again after 22.5 s without one", "state": "=private",
             "frame": "private", "t": "private"},
        ]
        stream = StringIO("\n".join(json.dumps(item) for item in events))
        rows = list(extract(stream, 1))
        self.assertEqual(rows[1], (1, 3, 36476, 2, "loading", "DAD", 20460, 1))
        self.assertEqual(rows[2][-2], 22500)
        self.assertNotIn("private", str(rows))
        self.assertEqual(next(extract(StringIO("{}"), 2))[5], "no_match")
        with self.assertRaises(ValueError):
            list(extract(StringIO("{"), 3))

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_check_in_korean_path(self):
        # --check writes only inside this disposable fixture. Empty stand-ins cannot launch.
        with TemporaryDirectory(prefix="경로 테스트 ") as tmp:
            folder = Path(tmp)
            for name, data in build.payload().items():
                dest = folder / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            exe = folder / "엔진" / "nvforever.exe"
            game = folder / "게임" / "Data"
            exe.parent.mkdir()
            exe.touch()
            game.mkdir(parents=True)
            (game / "FalloutNV.esm").touch()
            script = folder / "mods/Simple Interior Lighting Enhancement/nvse/plugins/scripts/gr_SILE.txt"
            ini = folder / "mods/Simple Interior Lighting Enhancement INI/config/SILE.ini"
            script.parent.mkdir(parents=True)
            ini.parent.mkdir(parents=True)
            src = b"GetCellFlag rCell 0 == ||\r\n"
            config = b"[Lights]\r\nfRadiusMult = 0\r\nfFadeMult = 0\r\n"
            script.write_bytes(src)
            ini.write_bytes(config)
            env = dict(os.environ, RC_NVF_EXE=str(exe), RC_NVF_DATA=str(game))

            def check(mode, success=True):
                proc = subprocess.run(["cmd.exe", "/d", "/c", "Start-RearCar-NVForever.cmd",
                                       mode, "--check"], cwd=folder, env=env, capture_output=True,
                                      stdin=subprocess.DEVNULL, timeout=30)
                if b"Close Mod Organizer 2" in proc.stderr:
                    self.skipTest("MO2 or NVForever is running")
                self.assertEqual(proc.returncode == 0, success, proc.stderr[:200])
                if success:
                    self.assertIn(b"Configuration and patch OK", proc.stdout)

            check("1")
            del env["RC_NVF_EXE"], env["RC_NVF_DATA"]
            check("2")
            check("3")
            local = folder / "NVForever-Local"
            self.assertEqual(json.loads((local / "paths.json").read_bytes()),
                             {"exe": str(exe), "data": str(game)})
            for name in build.LABELS:
                settings = (local / name / "NVForever.ini").read_text(encoding="utf-8")
                self.assertEqual("sCharGenQuest=001FFFF8" in settings, name == "TTW QA")
                self.assertEqual("sIntroMovie=" in settings, name == "TTW QA")
            patch = folder / "mods/RearCar NVForever Fixes/nvse/plugins/scripts/gr_SILE.txt"
            lights = folder / "mods/RearCar NVForever Lighting Fix/config/SILE.ini"
            self.assertEqual(patch.read_bytes(), b"(GetCellFlag rCell 0) == 0 ||\r\n")
            self.assertEqual(lights.read_bytes(), config.replace(b"= 0", b"= 1.0"))
            patch.write_bytes(b"custom")
            check("1", False)
            self.assertEqual(patch.read_bytes(), b"custom")
            self.assertEqual(script.read_bytes(), src)
            self.assertEqual(ini.read_bytes(), config)


if __name__ == "__main__":
    unittest.main()
