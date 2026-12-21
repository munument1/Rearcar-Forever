"""Regression tests for the pack-only script and HUD generators."""
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zlib

import compare_runs
import pack_ammo as ammo
from pack_check import Pack
import pack_hud
import pack_truck as truck
import pack_weapons as guns
from test_instance import plugin


def field(tag, value):
    return tag + struct.pack("<H", len(value)) + value


def group(tag, form, name, item=None, compressed=False, deleted=False):
    data = field(b"EDID", name + b"\0")
    if item is not None:
        data += field(b"NAM0", struct.pack("<I", item))
    flags = 0x20 if deleted else 0
    if compressed:
        flags |= 0x40000
        data = struct.pack("<I", len(data)) + zlib.compress(data)
    record = struct.pack("<4sIII8x", tag, len(data), flags, form) + data
    return struct.pack("<4sI4s12x", b"GRUP", 24 + len(record), tag) + record


class RuntimeTests(unittest.TestCase):
    def test_compass_masks_offscreen_markers_and_preserves_lower_layout(self):
        sample = (b'<rect name="MUX_Compass"><y><copy>40</copy><add>839</add></y></rect>'
                  b'<template name="MUX_Compass"><_x>0</_x><y>30</y></template>')
        patched = pack_hud.marker_layout(sample)
        self.assertIn(b'<onlyif src="io" trait="_MUX+PA"/>', patched)
        self.assertIn(b"<gte>-45</gte>", patched)
        self.assertIn(b"<lte>45</lte>", patched)
        self.assertIn(b"<y>71</y>", patched)
        self.assertIn(b"<add>839</add>", patched)
        self.assertRaises(ValueError, pack_hud.marker_layout, sample.replace(b"<_x>", b"<_u>"))

    def test_secondary_counter_does_not_replace_the_main_counter(self):
        rows = [b"\r\n"] * 665
        rows[7] = b'<menu name="HUDMainMenu">\r\n'
        rows[642] = b'<text name="Total">\r\n'
        rows[645] = b'<and src="io()" trait="_Addon+Counter"/>\r\n'
        rows[653] = b'<string><copy src="io()" trait="_Script+WeaponTotal"/></string>\r\n'
        rows[661] = b'</text>\r\n'
        buf = ammo.total_slot(b"".join(rows))
        self.assertEqual(buf.count(b'name="Total"'), 1)
        self.assertEqual(buf.count(b'name="RCFTotal"'), 1)
        self.assertEqual(buf.count(b'trait="_Script+WeaponTotal"'), 1)
        self.assertEqual(buf.count(b'trait="_RCF+WeaponTotal"'), 1)
        self.assertEqual(buf.count(b'trait="_RCF+ShowTotal"'), 2)
        self.assertIn(b"<_RCF+ShowTotal>0</_RCF+ShowTotal>", buf)

    def test_form_map_follows_final_override_and_master_slots(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            layer = Pack(base, base)
            plugins = ["Extra.esm", "Main.esm", "Patch.esp", "Last.esp"]
            (base / plugins[0]).write_bytes(plugin())
            main = plugin() + group(b"AMMO", 1, b"Bullet") + group(b"FLST", 2, b"Choices")
            main += group(b"WEAP", 3, b"Gun", 1, compressed=True)
            (base / plugins[1]).write_bytes(main)
            (base / plugins[2]).write_bytes(plugin("Main.esm") + group(b"WEAP", 3, b"Gun", 2))
            (base / plugins[3]).write_bytes(plugin("Main.esm") + group(b"WEAP", 3, b"Gun", 1, deleted=True))
            for end, rows in [(2, [("Gun", "Bullet", "AMMO")]),
                              (3, [("Gun", "Choices", "FLST")]), (4, [])]:
                plain = "\n".join(" ".join(row) for row in rows)
                with patch.object(ammo, "MAP_HASH", sha256(plain.encode()).hexdigest()):
                    self.assertEqual(ammo.mapping(layer, [base], plugins[:end]), rows)
            self.assertRaises(ValueError, ammo.mapping, layer, [base], plugins[:3])
            self.assertRaises(ValueError, ammo.resolve, 0xFF000001, ["main.esm"], {"main.esm": 0})

    def test_compressed_and_extended_fields(self):
        data = field(b"XXXX", struct.pack("<I", 4)) + b"EDID\0\0Gun\0"
        self.assertEqual(ammo.read_fields(data), ("Gun", 0))
        for bad in (data[:-1], b"XXXX\x02\0zz", b"x"):
            self.assertRaises(ValueError, ammo.read_fields, bad)
        for bad in (b"\0", struct.pack("<I", 3) + zlib.compress(b"broken"),
                    struct.pack("<I", ammo.LIMIT + 1) + b"x", bytes(16)):
            self.assertRaises(ValueError, ammo.payload, BytesIO(bad), len(bad), 0x40000)

    def test_ammo_script_has_one_fallback_per_gun_and_never_edits_inventory(self):
        rows = [(f"Weapon{i}", "AmmoTypes", "FLST") for i in range(9)]
        buf = ammo.callback(rows)
        self.assertEqual(buf.count(b"(rGun == "), 9)
        self.assertEqual(buf.count(b"rBase = AmmoTypes"), 3)
        self.assertNotIn(b"@RESOLVE@", buf)
        self.assertNotIn(b"\n", buf.replace(b"\r\n", b""))
        self.assertLess(max(map(len, buf.splitlines())), 512)
        for word in (b"AddItem", b"RemoveItem", b"SetWeaponAmmo", b"ForceSave"):
            self.assertNotIn(word, buf)

    def test_optional_weapons_retain_list_and_order(self):
        src = b"if iTest\r\n ListAddForm Group Weapon1\r\n ListAddForm Group Weapon2\r\nendif"
        with patch.dict(guns.HASHES, {guns.MILL: sha256(src).hexdigest()}), \
                patch.dict(guns.ROWS, {guns.MILL: 2}):
            out = guns.corrected(guns.MILL, src)
            self.assertLess(out.index(b'"Weapon1"'), out.index(b'"Weapon2"'))
            self.assertEqual(out.count(b"ListAddForm Group rRCFItem"), 2)
            self.assertEqual(out.count(b"GetType rRCFItem == 40"), 2)
            self.assertRaises(ValueError, guns.corrected, guns.MILL, src + b"extra")

    def test_mat49_and_projectile_only_touch_tested_expression(self):
        raw = (b'[{"mod": "FafnirUniqueTTWOverhaul.esp", "form": ["01F502"],'
               b' "folder": "Hit_9mmSMG"},\r\n]')
        src = b"test TempCloneForm (NVDLC04WeapSMMG WeapMinigun)\n"
        with patch.dict(guns.HASHES, {guns.FAF_CONFIG: sha256(raw).hexdigest(),
                                      guns.TMG: sha256(src).hexdigest()}):
            result = guns.corrected(guns.FAF_CONFIG, raw)
            self.assertEqual(len(result), len(raw) - 1)
            self.assertEqual(json.loads(result)[0]["form"], ["01F502"])
            self.assertEqual(guns.corrected(guns.TMG, src),
                             b"test TempCloneForm (GetWeapProj NVDLC04WeapSMMG)\n")

    def test_truck_guard_and_unchanged_gameplay(self):
        cb = truck.FILES[truck.CALLBACK]
        for gate in (b"GetQuestRunning tdxVanTravelQuest", b"bSound == 1",
                     b"fTimer >= 0", b"fTimer <= 0.05", b"Set tdxVanTravelQuest.fTimer To -0.01"):
            self.assertIn(gate, cb)
        for call in (b"Activate", b"EnablePlayerControls", b"tdxTTWLongTripQuest", b"GameHour",
                     b"RemoveItem", b"MoveTo", b"StartQuest", b"StopQuest", b"AddItem"):
            self.assertNotIn(call, cb)
        self.assertEqual(len(truck.FILES), 2)

    def test_pack_report_distinguishes_console_errors_from_severity(self):
        events = [
            dict(level="INFO", msg="console: Script error: console: unresolved name: q_SRC"),
            dict(level="WARN", msg="ui: uio\\example.txt: target missing"),
            dict(level="WARN", msg="ui: menus\\example.xml: bad tag"),
            dict(msg="AnimGroupOverride: 1403 entries from 513 files"),
            dict(msg="scripts: the start menu's MenuMode 1013 blocks ran, in 2.10 s; "
                     "slowest: IVScript (0x00) in Idle Variety.esp 1458.1 ms"),
            dict(msg="script: message tdxTruckFailMsg private text"),
            dict(msg="console: Consistent Pipboy Icons: the ini file private.ini is not formatted correctly"),
            dict(msg="script: message tdxTravelDisplayMenu private data"),
            dict(msg="script: message tdxTravelDisplayMenu2 private data"),
            dict(msg="script: menu 1001 (message tdxTravelDisplayMenu) answered (button 0)"),
            dict(msg="script: menu 1001 (message tdxTravelDisplayMenu) answered (button 8)"),
            dict(msg="script: menu 1001 (message TTWStartMessage) answered (button 0)"),
            dict(msg="script: message CG00ChooseSexMessage private text"),
            dict(msg="script: menu 1001 (message CG00ChooseSexMessage) answered (button 1)"),
            dict(msg="pilot: finding run_ended: private text"),
            dict(msg="player controls: all enabled"),
            dict(msg='script: 0x36001479 activated by 0x00000014: '
                     '{"result":"teleported","cell":"0x000DAEBB"}'),
        ]
        stream = StringIO("\n".join(map(json.dumps, events)))
        result = compare_runs.summarize(stream, "TEST", pack=True)
        self.assertEqual(result["ui_warn"], 2)
        self.assertEqual(result["uio_rows"], 1)
        self.assertEqual(result["anim_entries"], 1403)
        self.assertEqual(result["menu_ms"], 2100)
        self.assertEqual(result["idle_variety_ms"], 1458)
        self.assertEqual(result["tnw_preload_ms"], "")
        self.assertEqual(result["errors"], 0)
        for name in ["q_src", "script_errors", "controls_restored", "truck_exit_gs", "fuel_warning",
                     "cpi_invalid", "gps_open", "gps_choice_gs", "ttw_choice_dc", "pilot_findings",
                     "ttw_birth_prompt", "ttw_birth_answer"]:
            self.assertEqual(result[name], 1)
        self.assertNotIn("private", str(result))

    def test_stock_game_archive_cannot_replace_ttw(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / pack_hud.MISC).write_bytes(b"other")
            self.assertRaises(ValueError, pack_hud.ttw_menus, Pack(base, base), [base])

    def test_missing_pilot_summary_and_frame_gap_are_blank(self):
        def report(*events):
            stream = StringIO("\n".join(json.dumps({"msg": msg}) for msg in events))
            return compare_runs.summarize(stream, "RUN", pack=True)

        partial = report("pilot: finding run_ended: stopped at step 3")
        final = report("pilot: done: 1 chain(s), 4 steps (0 failed), 0 divergences, "
                       "0 findings, 0 soft locks in 36 s",
                       "start: first render frame finished 20.09 s after frame 1 ended")
        for name, value in [("pilot_steps", 4), ("pilot_failed", 0), ("pilot_soft_locks", 0),
                            ("first_render_gap_ms", 20090)]:
            self.assertEqual(partial[name], "")
            self.assertEqual(final[name], value)


if __name__ == "__main__":
    unittest.main()
