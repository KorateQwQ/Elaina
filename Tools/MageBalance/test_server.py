"""Local editor validation; only temporary files are written."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import threading
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import server


class DpsCurveTests(unittest.TestCase):
    # Controlled fixtures: users can change the real KL nodes without invalidating these tests.
    VALUES = [20, 30, 50, 80, 110, 150, 200, 250, 350, 400, 450, 500, 650, 900, 1100, 1200, 1300, 1800, 3500]
    SOURCE = "float[] stateDps = [\n20f, //initial\n30f,   //升级\n" + ",".join(str(v) + "f" for v in VALUES[2:]) + "];"

    def test_source_literals_and_comments(self):
        original = self.VALUES
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "KLDpsHelper.cs"
            source = self.SOURCE
            path.write_text(source.replace("20f,", "2.5e1F, /* ignore 999 */"), encoding="utf-8")
            self.assertEqual(server.read_dps_curve(path)["values"], [25] + original[1:])
            for replacement in ["30f,", "0f,", "20f + 1f,", "float.NaN,", "1e999f,"]:
                with self.subTest(replacement=replacement):
                    path.write_text(source.replace("20f,", replacement), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        server.read_dps_curve(path)

    def test_http_reads_edits_and_reports_invalid_source_without_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "KLDpsHelper.cs"
            source = self.SOURCE
            path.write_text(source, encoding="utf-8")
            http = server.make_server(0, dps_source_path=path)
            worker = threading.Thread(target=http.serve_forever, daemon=True)
            worker.start()
            url = f"http://127.0.0.1:{http.server_port}/api/dps-curve"
            try:
                with urlopen(url) as response:
                    self.assertEqual(json.load(response)["values"][0:2], [20, 30])
                    self.assertEqual(response.headers["Cache-Control"], "no-store")
                path.write_text(source.replace("20f,", "30f,").replace("30f,   //升级", "40f,   //升级"), encoding="utf-8")
                with urlopen(url) as response:
                    self.assertEqual(json.load(response)["values"][0:2], [30, 40])
                path.write_text("invalid", encoding="utf-8")
                with self.assertRaises(HTTPError) as error:
                    urlopen(url)
                self.assertEqual(error.exception.code, 422)
                self.assertIn("error", json.load(error.exception))
                path.write_text(source, encoding="utf-8")
                with urlopen(url) as response:
                    self.assertEqual(json.load(response)["values"][0:2], [20, 30])
                path.unlink()
                with self.assertRaises(HTTPError) as error:
                    urlopen(url)
                self.assertEqual(error.exception.code, 422)
            finally:
                http.shutdown()
                http.server_close()
                worker.join()


class BasicDesignTests(unittest.TestCase):
    def test_multi_missile_uses_a_valid_basic_shot(self):
        row = next(r for r in self.c['skills'] if r['id'] == 'MultiMissileSkill')
        self.assertEqual(row['basicShotId'], 'MagicMissileSkill')
        row['shotMultiplier'] = 1.4
        server.validate_payload(self.payload)
        for key, value in [('basicShotId', 'MultiMissileSkill'), ('basicShotId', 'Unknown'),
                           ('shotMultiplier', -1), ('shotMultiplier', 6), ('shotMultiplier', True)]:
            with self.subTest(key=key, value=value):
                bad = copy.deepcopy(self.payload)
                next(r for r in bad['configuration']['skills'] if r['id'] == row['id'])[key] = value
                with self.assertRaises(ValueError):
                    server.validate_payload(bad)

    def test_thunder_duration(self):
        row = next(r for r in self.c['skills'] if r['id'] == 'prototype.Lightning')
        row['durationSeconds'] = 9.5
        server.validate_payload(self.payload)
        for value in (0, 601, '15'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                row['durationSeconds'] = value
                server.validate_payload(self.payload)

    def test_energy_budget_round_trip_and_bounds(self):
        row = next(r for r in self.c['skills'] if r['id'] == 'FireBurstSkill')
        row.update(energyCost=0, energyBudget=6, energyEfficiency=.75)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'balance.json'
            server.atomic_save(path, self.payload)
            saved = json.loads(path.read_text(encoding='utf-8'))['configuration']['skills']
            self.assertIn(row, saved)
        for key, value in [('energyCost', 9), ('energyCost', -1), ('energyCost', 1.25), ('energyEfficiency', -1),
                           ('energyBudget', -1), ('energyBudget', 9), ('energyBudget', 1.25)]:
            with self.subTest(key=key, value=value):
                bad = copy.deepcopy(self.payload)
                bad['configuration']['skills'][0][key] = value
                with self.assertRaises(ValueError):
                    server.validate_payload(bad)

    def test_flight_configuration_round_trip_and_validation(self):
        row = next(row for row in self.c["skills"] if row["id"] == "FlightSkill")
        row.setdefault("flight", {})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "balance.json"
            server.atomic_save(path, self.payload)
            restored = json.loads(path.read_text(encoding="utf-8"))["configuration"]
            self.assertEqual(next(r for r in restored["skills"] if r["id"] == "FlightSkill"), row)
        for key, value in [("dashCooldownSeconds", 0), ("dashCooldownSeconds", .1), ("dashManaCost", -1),
                           ("boostManaPerSecond", True), ("baseSpeed", 0), ("handlingPercent", 0), ("handlingPercent", 101), ("dashRecoverySeconds", 0), ("dashRecoverySeconds", .6)]:
            with self.subTest(key=key, value=value):
                bad = copy.deepcopy(self.payload)
                next(r for r in bad["configuration"]["skills"] if r["id"] == "FlightSkill")["flight"][key] = value
                with self.assertRaises(ValueError):
                    server.validate_payload(bad)

    def test_independent_growth_origin_round_trip_and_validation(self):
        for category in ("basicAttacks", "skills"):
            for origin in (0, 1, 55, 1000):
                payload = copy.deepcopy(self.payload)
                row = payload["configuration"][category][0]
                row["growthStartLevel"] = origin
                server.validate_payload(payload)
                self.assertEqual(row["growthStartLevel"], origin)
            for origin in (-1, 1.5, 1001, None, True, "1"):
                payload = copy.deepcopy(self.payload)
                payload["configuration"][category][0]["growthStartLevel"] = origin
                with self.assertRaises(ValueError):
                    server.validate_payload(payload)

    def setUp(self):
        self.payload = json.loads(server.CONFIG_PATH.read_text(encoding="utf-8-sig"))
        self.c = self.payload["configuration"]
        self.c["basicAttacks"] = [
            dict(id="MagicMissileSkill", name="魔法飞弹", ratio=.8, cost=3, interval=.3, shots=1, unlockStageCap=5, unlockLevel=1, levelsPerPhase=2),
            dict(id="IceConeBasic1", name="冰锥普攻", ratio=.8, cost=10, interval=.5, shots=3, unlockStageCap=10, unlockLevel=6, levelsPerPhase=2),
        ]
        self.c["selectedBasicAttackId"] = "IceConeBasic1"

    def test_atomic_round_trip_preserves_basic_drafts_and_missile(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "balance.json"
            server.atomic_save(path, self.payload)
            restored = json.loads(path.read_text(encoding="utf-8"))["configuration"]
        self.assertEqual(restored["basicAttacks"], self.c["basicAttacks"])
        self.assertEqual(restored["selectedBasicAttackId"], "IceConeBasic1")

    def test_legacy_payload_rejected(self):
        self.c["version"] = 1
        with self.assertRaises(ValueError):
            server.validate_payload(self.payload)

    def test_growth_modes_round_trip_and_legacy_defaults(self):
        for category, interval in [("basicAttacks", 10), ("skills", 7)]:
            row = self.c[category][0]
            row["growthMode"] = "interval"
            row["levelInterval"] = interval
            row["maxLevel"] = 8
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "balance.json"
            server.atomic_save(path, self.payload)
            restored = json.loads(path.read_text(encoding="utf-8"))["configuration"]
        self.assertEqual(restored["basicAttacks"][0]["levelInterval"], 10)
        self.assertEqual(restored["skills"][0]["growthMode"], "interval")
        self.assertEqual(restored["skills"][0]["maxLevel"], 8)
        self.assertEqual(restored["basicAttacks"][0]["maxLevel"], 8)
        for row in self.c["basicAttacks"] + self.c["skills"]:
            row.pop("growthMode", None)
            row.pop("levelInterval", None)
            row.pop("maxLevel", None)
        server.validate_payload(self.payload)

    def test_growth_fields_reject_invalid_values_for_both_categories(self):
        for category in ["basicAttacks", "skills"]:
            for field, values in [("growthMode", ["unknown", "", None, 1, True, {}]),
                                  ("levelInterval", [0, -1, 1.5, 1001, "7", None, True]),
                                  ("maxLevel", [-1, 1.5, 1001, "8", None, True])]:
                for value in values:
                    payload = copy.deepcopy(self.payload)
                    payload["configuration"][category][0][field] = value
                    with self.subTest(category=category, field=field, value=value):
                        with self.assertRaises(ValueError):
                            server.validate_payload(payload)

    def test_reject_invalid_shots(self):
        for value in [0, 1.5, 101, True, "3"]:
            with self.subTest(value=value):
                self.c["basicAttacks"][1]["shots"] = value
                with self.assertRaises(ValueError):
                    server.validate_payload(self.payload)

    def test_reject_unknown_or_invalid_selection(self):
        for value in ["missing", [], None]:
            self.c["selectedBasicAttackId"] = value
            with self.assertRaises(ValueError):
                server.validate_payload(self.payload)

    def test_reject_cross_category_duplicate(self):
        self.c["skills"][0]["id"] = "IceConeBasic1"
        with self.assertRaises(ValueError):
            server.validate_payload(self.payload)

    def test_active_curve_limit_follows_pricing(self):
        k_skill, ratio_skill = self.c["skills"][:2]
        k_skill.pop("ratio", None)
        ratio_skill["ratio"] = .2
        k_skill["ratioCurve"] = [[1, 150], [50, 200]]
        ratio_skill["ratioCurve"] = [[1, .1], [50, 5]]
        server.validate_payload(self.payload)
        for row, value in [(k_skill, 200.5), (ratio_skill, 5.5)]:
            original = row["ratioCurve"]
            row["ratioCurve"] = [[1, value]]
            with self.subTest(id=row["id"]):
                with self.assertRaises(ValueError):
                    server.validate_payload(self.payload)
            row["ratioCurve"] = original

    def test_percent_investment_needs_fixed_cost(self):
        self.c["skills"][0].update(cost=0, costPercent=8)
        with self.assertRaises(ValueError):
            server.validate_payload(self.payload)

    def test_cd_ratio_defaults_and_validates(self):
        self.c["skills"][0].pop("cdRatio", None)
        server.validate_payload(self.payload)
        self.assertEqual(self.c["skills"][0]["cdRatio"], 1)
        self.c["skills"][0]["cdRatio"] = .5
        server.validate_payload(self.payload)
        self.assertEqual(self.c["skills"][0]["cdRatio"], .5)
        for value in [-.1, 1.1, "0.5"]:
            self.c["skills"][0]["cdRatio"] = value
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    server.validate_payload(self.payload)

    def test_conversion_rate_accepts_up_to_two_hundred(self):
        for value in [0, 3.5, 40, 100, 130, 200]:
            self.c["skills"][0]["k"] = value
            server.validate_payload(self.payload)
        for value in [-.1, 200.1]:
            self.c["skills"][0]["k"] = value
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    server.validate_payload(self.payload)

    def test_ratio_curve_round_trips_and_validates(self):
        curve = [[1, 1], [10, .9], [20, .8], [35, .7], [50, .6]]
        self.c["basicAttacks"][0]["ratioCurve"] = curve
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "balance.json"
            server.atomic_save(path, self.payload)
            restored = json.loads(path.read_text(encoding="utf-8"))["configuration"]
        self.assertEqual(restored["basicAttacks"][0]["ratioCurve"], curve)
        for value in [[], None]:
            self.c["basicAttacks"][0]["ratioCurve"] = value
            server.validate_payload(self.payload)
        bad = [[[10, 1], [5, .5]], [[1, 1], [1, .5]], [[0, 1]], [[1001, 1]], [[1.5, 1]], [[1, 5.1]], [[1, -1]],
               [[1]], [[1, 1, 1]], [["1", 1]], [[1, True]], {"1": 1}, "1:1", [[i, 1] for i in range(1, 18)]]
        for value in bad:
            self.c["basicAttacks"][0]["ratioCurve"] = value
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    server.validate_payload(self.payload)

    def test_occupy_ratio_defaults_and_validates(self):
        self.c.pop("occupyRatio", None)
        server.validate_payload(self.payload)
        self.assertEqual(self.c["occupyRatio"], 0)
        for value in [0, 1, 5]:
            self.c["occupyRatio"] = value
            server.validate_payload(self.payload)
        for value in [-.1, 5.1, "1", None]:
            self.c["occupyRatio"] = value
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    server.validate_payload(self.payload)

    def test_loadouts_round_trip_and_are_optional(self):
        self.assertEqual(len(self.c["loadouts"]), server.LOADOUT_STAGES)
        self.c["loadouts"][2]["maxLife"] = 405
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "balance.json"
            server.atomic_save(path, self.payload)
            restored = json.loads(path.read_text(encoding="utf-8"))["configuration"]
        self.assertEqual(restored["loadouts"], self.c["loadouts"])
        self.c.pop("loadouts")
        server.validate_payload(self.payload)

    def test_reject_invalid_loadouts(self):
        def edit(path, value):
            def apply(c):
                target = c["loadouts"]
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
            return apply
        cases = [
            lambda c: c["loadouts"].pop(),
            lambda c: c.update(loadouts={}),
            edit([3, "stage"], 5),
            edit([0, "stage"], True),
            edit([0, "name"], " "),
            edit([0, "name"], "x" * 65),
            edit([0, "armor"], "../x"),
            edit([0, "slots"], 8),
            edit([0, "items"], []),
            edit([0, "items", 0, "id"], 3),
            edit([0, "items", 0, "prefix"], "a b"),
            edit([0, "baseMana"], 30),
            edit([0, "baseMana"], 220),
            edit([0, "maxLife"], 390),
            edit([0, "maxLife"], 403),
            edit([0, "maxLife"], 520),
        ]
        for index, mutate in enumerate(cases):
            payload = copy.deepcopy(self.payload)
            mutate(payload["configuration"])
            with self.subTest(case=index):
                with self.assertRaises(ValueError):
                    server.validate_payload(payload)

    def test_missile_has_no_special_case(self):
        self.c["basicAttacks"][0]["shots"] = 3
        server.validate_payload(self.payload)

    def test_http_v2_read_save_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "SkillBalance.json"
            server.atomic_save(path, self.payload)
            http = server.make_server(0, path)
            worker = threading.Thread(target=http.serve_forever, daemon=True)
            worker.start()
            base = f"http://127.0.0.1:{http.server_port}"
            try:
                with urlopen(base + "/api/info") as response:
                    self.assertEqual(json.load(response)["schema"], "elaina-mage-balance-v2")
                self.c["basicAttacks"][1]["ratio"] = .6
                request = Request(base + "/api/skill-balance", data=json.dumps(self.payload).encode(),
                                  headers={"Content-Type": "application/json", "Origin": base}, method="PUT")
                with urlopen(request) as response:
                    self.assertTrue(json.load(response)["saved"])
                with urlopen(base + "/api/skill-balance") as response:
                    self.assertEqual(json.load(response)["data"]["configuration"]["basicAttacks"][1]["ratio"], .6)
            finally:
                http.shutdown()
                http.server_close()
                worker.join()


if __name__ == "__main__":
    unittest.main()
