import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

import reportforge


APP = Path(reportforge.__file__)


class ReportTests(unittest.TestCase):
    def setUp(self):
        with ZipFile(APP.with_name("PMGateAI_APP010_ReportForge_GapClosure_v0_2.zip")) as archive:
            self.model = json.loads(archive.read("fixtures/report-model.json"))

    def test_cli_replays_fixture_and_preserves_lineage(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "model.json"
            source.write_text(json.dumps(self.model), encoding="utf-8")
            outputs = [root / "first.html", root / "replay.html"]
            for output in outputs:
                subprocess.run([sys.executable, "-B", str(APP), "render", str(source), str(output)],
                               check=True, capture_output=True)
            self.assertEqual(outputs[0].read_bytes(), outputs[1].read_bytes())
            html = outputs[0].read_text(encoding="utf-8")
        for number, source in enumerate(self.model["sources"], 1):
            self.assertIn(f'href="#source-{number}"', html)
            self.assertIn(f'id="source-{number}"', html)
            self.assertIn(source["payload_sha256"], html)
        self.assertIn(self.model["limitations"][0], html)

    def test_missing_claim_value_is_explicit(self):
        claim = self.model["sections"][0]["claims"][0]
        claim.update(state="unknown", value=None)
        self.assertIn(b"<dd>Unknown <small>(unknown,", reportforge.render(self.model))

    def test_build_replays_archived_payload_and_rejects_digest_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            definition = root / "local-definition.json"
            definition.write_bytes((APP.parent / "examples/local-definition.json").read_bytes())
            source = root / "reference/calc/payload.json"
            source.parent.mkdir(parents=True)
            with ZipFile(APP.with_name("PMGateAI_APP010_ReportForge_GapClosure_v0_2.zip")) as archive:
                raw = archive.read("reference/calc/payload.json")
            source.write_bytes(raw)
            command = [sys.executable, "-B", str(APP), "build", str(definition)]
            report, replay = root / "report.html", root / "replay.html"
            for output in (report, replay):
                subprocess.run([*command, str(output)], check=True, capture_output=True)
            html = report.read_bytes()
            self.assertEqual(html, replay.read_bytes())
            self.assertEqual(raw, source.read_bytes())
            self.assertIn(b"165 item", html)
            self.assertIn(b"<dd>Unknown <small>(unknown,", html)
            self.assertIn(b'href="#source-1"', html)
            self.assertIn(b'id="source-1"', html)
            self.assertIn(sha256(raw).hexdigest().encode(), html)
            self.assertIn(b"payload_digest_only", html)
            source.write_bytes(raw + b"\n")
            rejected = root / "rejected.html"
            result = subprocess.run([*command, str(rejected)], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"Payload digest mismatch", result.stderr)
            self.assertFalse(rejected.exists())

    def test_escapes_markup_and_rejects_inconsistent_evidence(self):
        self.model["title"] = "<script>alert(1)</script>"
        html = reportforge.render(self.model)
        self.assertNotIn(b"<script>", html)
        self.assertIn(b"&lt;script&gt;", html)
        self.model["sections"][0]["claims"][0]["payload_sha256"] = "wrong"
        with self.assertRaisesRegex(ValueError, "inconsistent source"):
            reportforge.render(self.model)
