"""Standalone renderer compatibility and evidence regression tests."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

import reportforge as rf

ROOT = Path(__file__).resolve().parent
CLI = ROOT / "reportforge.py"


class RenderingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "count.json"
        self.source.write_bytes(b'{"observed":17,"zero":0,"flag":false,"missing":null,"text":"<b>sample</b>"}\n')
        self.definition = json.loads((ROOT / "examples/review/definition.json").read_bytes())
        self.definition["sources"][0]["payload_sha256"] = sha256(self.source.read_bytes()).hexdigest()
        self.path = self.root / "definition.json"
        self.write()

    def write(self, branded=True):
        data = deepcopy(self.definition)
        if branded:
            data.update(version="0.2.1", render_profile="evidence-narrative-v1")
        self.path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data

    def cli(self, *args, code=0):
        run = subprocess.run([sys.executable, "-B", str(CLI), *map(str, args)],
                             capture_output=True, timeout=20)
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return run

    def test_historical_example_lf_and_crlf(self):
        source = (ROOT / "examples/review/count.json").read_bytes()
        self.assertEqual(sha256(source).hexdigest(), "f9516b72ca0025a891cf8580d7bb4ffa5ab62a5bc55800e8e88218ef32d8e314")
        self.source.write_bytes(source)
        definition = (ROOT / "examples/review/definition.json").read_bytes().replace(b"\r\n", b"\n")
        for raw, expected in ((definition, "185ee7e13829e4c63b91557a5e160aa1addc682786f8ccc139546940eb4be38b"),
                              (definition.replace(b"\n", b"\r\n"), "b4d78a2cffd6266f077402251546f713c1c7d4ff2085fd14f6a99e43f536bf74")):
            with self.subTest(expected=expected):
                self.path.write_bytes(raw)
                model = rf.build(self.path)
                self.assertNotIn("render_profile", model)
                html = rf.render(model)
                self.assertEqual(sha256(html).hexdigest(), expected)
                self.assertEqual(rf.render(dict(model, render_profile="legacy-v1")), html)

    def test_branded_build_check_verify_and_render(self):
        before = self.path.read_bytes(), self.source.read_bytes()
        one, two, three = (self.root / n for n in ("one.html", "two.html", "three.html"))
        self.cli("build", self.path, one)
        self.cli("build", self.path, two)
        model = rf.build(self.path)
        model_path = self.root / "model.json"
        model_path.write_text(json.dumps(model), encoding="utf-8")
        self.cli("render", model_path, three)
        html = one.read_bytes()
        self.assertEqual(html, two.read_bytes())
        self.assertEqual(html, three.read_bytes())
        self.assertEqual(html, rf.render(model))
        expected = sha256(html).hexdigest()
        self.assertEqual(json.loads(self.cli("check", self.path).stdout), {"status":"valid", "html_sha256":expected})
        self.assertEqual(json.loads(self.cli("verify", self.path, one).stdout), {"status":"matched", "html_sha256":expected})
        self.assertEqual(before, (self.path.read_bytes(), self.source.read_bytes()))
        for token in (b'PMGate Narrate', b'evidence-narrative-v1', b'Generated, unreviewed', b'17 items', b'Unknown', b'payload_digest_only', b'No commentary provided.', b'Operational execution is not authorized.', b'@media print', b'@media(max-width:600px)', sha256(before[0]).hexdigest().encode(), sha256(before[1]).hexdigest().encode()):
            self.assertIn(token, html)
        self.assertNotIn(b'<script', html)
        self.assertNotIn(b'<link ', html)

    def test_version_profile_combinations(self):
        for version, profile, valid in (("0.2.0", None, True), ("0.2.0", "legacy-v1", True), ("0.2.1", "evidence-narrative-v1", True), ("0.2.0", "evidence-narrative-v1", False), ("0.2.1", None, False), ("0.2.1", "legacy-v1", False), ("0.2.1", "future-v2", False), ("9.0", "evidence-narrative-v1", False), ("0.2.1", [], False)):
            with self.subTest(version=version, profile=profile):
                data = dict(self.definition, version=version)
                if profile is not None: data["render_profile"] = profile
                self.path.write_text(json.dumps(data), encoding="utf-8")
                if valid:
                    self.assertEqual(rf.build(self.path)["version"], version)
                else:
                    with self.assertRaises(ValueError): rf.build(self.path)
        self.write()
        model = rf.build(self.path)
        model["render_profile"] = None
        with self.assertRaises(ValueError): rf.render(model)

    def test_profiles_do_not_cross_verify(self):
        self.write(False)
        legacy = self.root / "legacy.html"
        self.cli("build", self.path, legacy)
        self.write(True)
        branded = self.root / "branded.html"
        self.cli("build", self.path, branded)
        self.assertIn(b"Report differs from replay", self.cli("verify", self.path, legacy, code=2).stderr)
        self.write(False)
        self.assertIn(b"Report differs from replay", self.cli("verify", self.path, branded, code=2).stderr)

    def test_unknown_zero_false_and_markup(self):
        self.definition["title"] = "<script>title</script>"
        self.definition["commentary"] = [{"author":"Reviewer & team", "text":"<img src=x onerror=alert(1)>"}]
        for field in ("zero", "flag", "missing", "text"):
            self.definition["sources"][0]["claims"].append({"label":field, "pointer":"/" + field})
        self.write()
        model = rf.build(self.path)
        states = {c["label"]:(c["state"], c["value"]) for c in model["sections"][0]["claims"]}
        self.assertEqual(states["zero"], ("recorded", 0))
        self.assertEqual(states["flag"], ("recorded", False))
        self.assertEqual(states["missing"], ("unknown", None))
        self.assertEqual(states["Expected count"], ("unknown", None))
        html = rf.render(model)
        for token in (b'&lt;script&gt;title&lt;/script&gt;', b'Reviewer &amp; team', b'&lt;img src=x onerror=alert(1)&gt;', b'&lt;b&gt;sample&lt;/b&gt;', b'<dd>0<small>', b'<dd>false<small>', b'class="claim unknown"'):
            self.assertIn(token, html)
        self.assertNotIn(b'<script>', html)
        self.assertNotIn(b'<img ', html)

    def test_multiple_sources_keep_distinct_attribution(self):
        other = deepcopy(self.definition["sources"][0])
        other.update(id="second", path="second.json", record_id="second-record")
        raw = b'{"observed":42}\n'
        (self.root / "second.json").write_bytes(raw)
        other["payload_sha256"] = sha256(raw).hexdigest()
        self.definition["sources"].append(other)
        self.write()
        html = rf.render(rf.build(self.path))
        for number in (1,2):
            self.assertIn(f'id="source-{number}"'.encode(), html)
            self.assertIn(f'href="#source-{number}"'.encode(), html)
        self.assertIn(b'42 items', html)
        self.assertIn(sha256(raw).hexdigest().encode(), html)

    def test_inconsistent_model_rejected_in_both_profiles(self):
        for branded in (False, True):
            self.write(branded)
            model = rf.build(self.path)
            model["sections"][0]["claims"][0]["payload_sha256"] = "wrong"
            with self.assertRaisesRegex(ValueError, "inconsistent source"):
                rf.render(model)

    def test_source_digest_mismatch_does_not_publish(self):
        self.source.write_bytes(b'{"observed":18}\n')
        report = self.root / "report.html"
        run = self.cli("build", self.path, report, code=2)
        self.assertIn(b"Payload digest mismatch", run.stderr)
        self.assertFalse(report.exists())

    def test_modified_html_and_definition_rejected(self):
        report = self.root / "report.html"
        self.cli("build", self.path, report)
        original = report.read_bytes()
        report.write_bytes(original + b"\n")
        self.cli("verify", self.path, report, code=2)
        self.assertEqual(report.read_bytes(), original + b"\n")
        report.write_bytes(original)
        self.path.write_bytes(self.path.read_bytes() + b"\n")
        self.cli("verify", self.path, report, code=2)
        self.assertEqual(report.read_bytes(), original)

    def test_existing_destination_preserved(self):
        report = self.root / "report.html"
        report.write_bytes(b"existing")
        self.cli("build", self.path, report, code=2)
        self.assertEqual(report.read_bytes(), b"existing")

    def test_unsupported_claim_types_rejected(self):
        self.definition["sources"][0]["claims"][0]["pointer"] = "/number"
        raw = b'{"number":1.5}'
        self.source.write_bytes(raw)
        self.definition["sources"][0]["payload_sha256"] = sha256(raw).hexdigest()
        self.write()
        with self.assertRaisesRegex(ValueError, "Claim must select"):
            rf.build(self.path)

    def test_execution_authorization_rejected(self):
        self.definition["execution_allowed"] = True
        self.write()
        with self.assertRaises(ValueError): rf.build(self.path)


if __name__ == "__main__":
    unittest.main()
