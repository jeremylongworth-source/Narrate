"""Build a standalone report from original synthetic evidence."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class SmokeTests(unittest.TestCase):
    def test_build_and_replay_without_archive(self):
        cli = Path(__file__).with_name("reportforge.py").resolve()
        with TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "count.json"
            raw = b'{"observed":17}\n'
            source.write_bytes(raw)
            digest = sha256(raw).hexdigest()
            definition = root / "definition.json"
            definition.write_text(json.dumps({
                "version": "0.2.0", "execution_allowed": False, "report_id": "smoke-count",
                "title": "Synthetic count review", "as_of": "2026-11-28T00:00:00Z",
                "commentary": [],
                "sources": [{
                    "id": "count", "path": source.name, "payload_sha256": digest,
                    "record_id": "count-17", "native_status": "synthetic",
                    "source_created_at": None, "producer": {"id": "smoke"},
                    "native_contract": {"version": "1"}, "gaps": [], "review_requirements": [],
                    "provenance_refs": [], "claims": [
                        {"label": "Observed count", "pointer": "/observed", "unit": "items"},
                        {"label": "Expected count", "pointer": "/expected"},
                    ],
                }],
            }), encoding="utf-8")
            command = [sys.executable, "-B", str(cli), "build", str(definition)]
            report, replay, rejected = (root / name for name in ("report.html", "replay.html", "bad.html"))
            for output in (report, replay):
                subprocess.run([*command, str(output)], check=True, capture_output=True, timeout=15)
            html = report.read_bytes()
            definition_bytes = definition.read_bytes()
            self.assertEqual(html, replay.read_bytes())
            for expected in (b"17 items", b"<dd>Unknown", b"Generated, unreviewed",
                             b'href="#source-1"', b'id="source-1"', digest.encode(),
                             sha256(definition_bytes).hexdigest().encode()):
                self.assertIn(expected, html)
            self.assertEqual(source.read_bytes(), raw)
            verify = [sys.executable, "-B", str(cli), "verify", str(definition), str(report)]
            matched = subprocess.check_output(verify, timeout=15)
            self.assertEqual(json.loads(matched), {"status": "matched", "html_sha256": sha256(html).hexdigest()})
            self.assertEqual(report.read_bytes(), html)
            definition.write_bytes(definition_bytes + b"\n")
            changed_definition = subprocess.run(verify, capture_output=True, timeout=15)
            self.assertEqual(changed_definition.returncode, 2)
            self.assertIn(b"Report differs from replay", changed_definition.stderr)
            self.assertEqual(report.read_bytes(), html)
            definition.write_bytes(definition_bytes)
            altered = html + b"\n"
            report.write_bytes(altered)
            mismatch = subprocess.run(verify, capture_output=True, timeout=15)
            self.assertEqual(mismatch.returncode, 2)
            self.assertIn(b"Report differs from replay", mismatch.stderr)
            self.assertEqual(report.read_bytes(), altered)
            source.write_bytes(b'{"observed":18}\n')
            stale = subprocess.run(verify, capture_output=True, timeout=15)
            self.assertEqual(stale.returncode, 2)
            self.assertIn(b"Payload digest mismatch", stale.stderr)
            failed = subprocess.run([*command, str(rejected)], capture_output=True, timeout=15)
            self.assertEqual(failed.returncode, 2, failed.stdout + failed.stderr)
            self.assertIn(b"Payload digest mismatch", failed.stderr)
            self.assertFalse(rejected.exists())
