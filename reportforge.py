"""Build and render local APP-010 evidence reports as standalone HTML."""

import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys


LEGACY_PROFILE = "legacy-v1"
NARRATE_PROFILE = "evidence-narrative-v1"

# Fixed assets are part of this renderer version. Do not alter them in place.
NARRATE_CSS = """
:root{color-scheme:light;--navy:#12283B;--ink:#14283A;--muted:#4B6073;--accent:#9F1239;--wash:#FFF1F2;--line:#D5E0E7;--surface:#FFFFFF}
*{box-sizing:border-box}
body{margin:0;background:#F1F5F7;color:var(--ink);font:16px/1.6 system-ui,"Segoe UI",sans-serif;overflow-wrap:anywhere}
.masthead{background:var(--navy);color:white;border-bottom:4px solid var(--accent)}
.masthead-inner{max-width:1080px;margin:auto;padding:18px 32px;display:flex;align-items:center;gap:14px}
.masthead svg{width:42px;height:42px;flex:none}
.brand{font-size:1.3rem;font-weight:700;line-height:1.2}.tagline{font-size:.85rem;color:#FECDD3;margin-top:3px}
main{max-width:1080px;margin:28px auto;padding:0 32px 32px}
.report-header{padding:26px 30px;background:white;border:1px solid var(--line);border-top:4px solid var(--accent);border-radius:12px}
.eyebrow{margin:0;color:var(--accent);font-weight:700;text-transform:uppercase;letter-spacing:.1em;font-size:.75rem}
h1{font-size:clamp(1.65rem,4vw,2.6rem);line-height:1.18;margin:.35rem 0 1rem;letter-spacing:-.025em}
h2{font-size:1.25rem;margin:1.6rem 0 .75rem;line-height:1.35}h3{font-size:1.05rem;margin:0 0 14px}
p{margin:.55rem 0}.meta{color:var(--muted);font-size:.88rem}.meta code{font-size:.82rem}
.status{display:inline-block;background:var(--wash);color:var(--accent);border:1px solid #FECDD3;padding:4px 12px;border-radius:6px;font-weight:700;font-size:.88rem}
.review-note{color:var(--muted);font-size:.9rem;margin-top:.8rem}
.panel,.finding-group,.source-record{background:white;border:1px solid var(--line);border-radius:10px;padding:20px;margin:12px 0}
.panel h2{margin:0 0 8px}.limitations{border-left:4px solid var(--accent)}.limitations ul{padding-left:1.2rem;margin:.4rem 0}
.claims{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:12px;margin:0}
.claim{padding:16px;background:#F6F9FA;border:1px solid var(--line);border-radius:8px;min-width:0}
.claim dt{font-weight:650;color:var(--muted);font-size:.87rem;margin:0 0 6px}
.claim dd{margin:0;font-size:1.45rem;font-weight:700;line-height:1.35;color:var(--accent);white-space:pre-wrap}
.claim.unknown{background:var(--wash);border-color:#FECDD3}.claim.unknown dd{color:var(--ink)}
.claim small{display:block;margin-top:8px;font-size:.78rem;font-weight:400;color:var(--muted);white-space:normal}
.source-record dl{display:grid;grid-template-columns:minmax(110px,1fr) minmax(0,3fr);margin:0;gap:0}
.source-record dt,.source-record dd{padding:8px 4px;border-bottom:1px solid var(--line);margin:0;min-width:0;font-size:.88rem}
.source-record dt{font-weight:650;color:var(--muted)}.source-record dd{white-space:pre-wrap}
.commentary p{white-space:pre-wrap}.commentary strong{color:var(--navy)}
a{color:var(--accent);text-underline-offset:3px}a:focus-visible{outline:3px solid var(--accent);outline-offset:4px}
code{font-family:ui-monospace,Consolas,monospace;overflow-wrap:anywhere;white-space:normal}
footer{border-top:1px solid var(--line);margin:28px 0 0;padding:14px 0 0;color:var(--muted);font-size:.8rem}
@media(max-width:600px){main{margin:16px auto;padding:0 12px 20px}.masthead-inner{padding:14px 16px}.report-header,.panel,.finding-group,.source-record{padding:16px}.source-record dl{display:block}.source-record dt{border:0;padding-bottom:0}.source-record dd{padding-top:2px}.claim dd{font-size:1.25rem}}
@media print{body{background:white;font-size:10pt}.masthead{background:white;color:var(--ink);border-bottom:2px solid var(--accent)}.masthead-inner{padding:0 0 12pt}.tagline{color:var(--accent)}main{max-width:none;margin:0;padding:0}.report-header,.panel,.finding-group,.source-record{box-shadow:none;border-color:#BCC8D0;padding:10pt}.claims{display:block}.claim{margin:6pt 0;break-inside:avoid}.claim dd{font-size:14pt}.source-record dl{display:block}.source-record dt{border:0;padding-bottom:0}.source-record dd{padding-top:2px}.source-record dt,h2,h3{break-after:avoid}a{color:var(--ink)}footer{font-size:9pt}}
"""
NARRATE_MARK = '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512" aria-hidden="true" focusable="false"><title>PMGate Narrate Evidence Narrative symbol</title><g transform="translate(0 0) scale(6.4)"><rect width="80" height="80" rx="16" fill="#9F1239"/><path d="M25 18 H51 L64 31 V64 H25 Z M51 18 V31 H64" fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linejoin="round"/><path d="M34 37 H55 M34 46 H55 M34 55 H48" fill="none" stroke="#FFFFFF" stroke-width="3.8" stroke-linecap="round"/><circle cx="16" cy="37" r="3.7" fill="#FECDD3"/><circle cx="16" cy="46" r="3.7" fill="#FECDD3"/><circle cx="16" cy="55" r="3.7" fill="#FECDD3"/></g></svg>'


def render_profile(document):
    version = document.get("version")
    profile = document.get("render_profile", LEGACY_PROFILE)
    if version == "0.2.0" and profile == LEGACY_PROFILE:
        return profile
    if version == "0.2.1" and profile == NARRATE_PROFILE:
        return profile
    raise ValueError("Unsupported report version or render profile")


def read_json(path):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate JSON key")
        return result

    def reject_constant(value):
        raise ValueError(f"Invalid JSON constant: {value}")

    with path.open("rb") as stream:
        data = stream.read(1048577)
    if len(data) > 1048576:
        raise ValueError("JSON input exceeds 1 MiB")
    return data, json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                            parse_constant=reject_constant)


def claim_value(document, pointer):
    if not isinstance(pointer, str) or not pointer.startswith("/") or re.search(r"~(?![01])", pointer):
        raise ValueError("Expected a nonempty JSON Pointer")
    for segment in pointer[1:].split("/"):
        key = segment.replace("~1", "/").replace("~0", "~")
        if isinstance(document, dict) and key in document:
            document = document[key]
        elif isinstance(document, list) and re.fullmatch(r"0|[1-9][0-9]{0,8}", key) and int(key) < len(document):
            document = document[int(key)]
        else:
            return None
    if type(document) not in (str, int, bool, type(None)):
        raise ValueError("Claim must select a string, integer, Boolean, or null")
    if isinstance(document, str) and len(document) > 10000:
        raise ValueError("Claim value exceeds 10,000 characters")
    return document


def build(definition_path):
    definition_bytes, definition = read_json(definition_path)
    if (definition["version"] not in ("0.2.0", "0.2.1") or definition["execution_allowed"] is not False
            or not isinstance(definition["sources"], list) or not 1 <= len(definition["sources"]) <= 7):
        raise ValueError("Expected a local v0.2.0 or v0.2.1 definition with one to seven sources")
    profile = render_profile(definition)
    model = {key: definition[key] for key in ("version", "report_id", "title", "as_of", "commentary")}
    if "render_profile" in definition:
        model["render_profile"] = profile
    model.update(status="generated_unreviewed", execution_allowed=False, sources=[], sections=[],
                 definition_sha256=sha256(definition_bytes).hexdigest(), engine="reportforge-local-json-1",
                 limitations=["Values are recorded assertions from local JSON; verify their relevance and accuracy.",
                              "Payload digests check consistency with the supplied pins.",
                              "Missing pointers and null values are shown as Unknown."])
    root = definition_path.resolve().parent
    for source in definition["sources"]:
        relative = Path(source["path"])
        path = (root / relative).resolve()
        if relative.anchor or not path.is_relative_to(root):
            raise ValueError("Source path must stay within the definition directory")
        raw, document = read_json(path)
        digest = sha256(raw).hexdigest()
        if digest != source["payload_sha256"]:
            raise ValueError(f"Payload digest mismatch for {source['id']}")
        if not isinstance(source["claims"], list) or not 1 <= len(source["claims"]) <= 100:
            raise ValueError("Expected one to 100 claims per source")
        source_id = source["id"]
        model["sources"].append({
            "source_id": source_id, "record_id": source["record_id"],
            "native_status": source["native_status"], "source_created_at": source["source_created_at"],
            "producer": source["producer"], "native_contract": source["native_contract"],
            "gaps": source["gaps"], "review_requirements": source["review_requirements"],
            "provenance_refs": source["provenance_refs"], "payload_sha256": digest,
            "envelope_sha256": None, "schema_sha256": None, "validation_level": "payload_digest_only",
        })
        claims = []
        for claim in source["claims"]:
            pointer = claim["pointer"]
            value = claim_value(document, pointer)
            claims.append({
                "label": claim["label"], "unit": claim.get("unit"), "pointer": pointer,
                "source_id": source_id, "payload_sha256": digest, "value": value,
                "state": "unknown" if value is None else "recorded", "kind": "source_recorded",
            })
        model["sections"].append({"source_id": source_id, "claims": claims})
    return model


def render(model):
    branded = render_profile(model) == NARRATE_PROFILE
    if model["version"] not in ("0.2.0", "0.2.1") or model["status"] != "generated_unreviewed" or model["execution_allowed"] is not False:
        raise ValueError("Expected an unreviewed, non-executable v0.2.0 or v0.2.1 report model")

    def display(value):
        if value is None:
            return "Unknown"
        if isinstance(value, (dict, list, bool)):
            value = json.dumps(value, ensure_ascii=False, sort_keys=True)
        return escape(str(value))

    title = display(model["title"])
    if branded:
        parts = [
            '<!doctype html><html lang="en"><head><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            f'<meta name="narrate-render-profile" content="{NARRATE_PROFILE}">',
            f"<title>{title}</title><style>{NARRATE_CSS}</style></head><body>",
            '<header class="masthead"><div class="masthead-inner">',
            NARRATE_MARK,
            '<div><div class="brand">PMGate Narrate</div>',
            '<div class="tagline">Turn evidence into understanding.</div></div></div></header>',
            '<main><header class="report-header"><p class="eyebrow">Evidence report</p>',
            f"<h1>{title}</h1>",
            '<p><span class="status">Generated, unreviewed</span></p>',
            f'<p class="meta">Report {display(model["report_id"])} · As of {display(model["as_of"])}</p>',
            '<p class="review-note">Human review required. Operational execution is not authorized.</p>',
        ]
        if model.get("engine") == "reportforge-local-json-1":
            parts.append(f'<p class="meta">Definition SHA-256 <code>{display(model["definition_sha256"])}</code></p>')
        parts.extend([
            '</header><section class="panel limitations"><h2>Limitations</h2><ul>',
            *(f"<li>{display(item)}</li>" for item in model["limitations"]),
            '</ul></section><section aria-labelledby="findings-title"><h2 id="findings-title">Recorded findings</h2>',
        ])
    else:
        parts = [
            '<!doctype html><html lang="en"><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            f"<title>{title}</title><body><main><h1>{title}</h1>",
            f'<p>Report {display(model["report_id"])} · As of {display(model["as_of"])} · Generated, unreviewed</p>',
        ]
        if model.get("engine") == "reportforge-local-json-1":
            parts.append(f'<p>Definition SHA-256 <code>{display(model["definition_sha256"])}</code></p>')
        parts.extend([
            "<h2>Limitations</h2><ul>",
            *(f"<li>{display(item)}</li>" for item in model["limitations"]),
            "</ul><h2>Author commentary</h2>",
            *(f'<p><strong>{display(note["author"])}</strong> {display(note["text"])}</p>'
              for note in model["commentary"]),
        ])
    sources = {}
    for number, source in enumerate(model["sources"], 1):
        source_id = source["source_id"]
        if not isinstance(source_id, str) or not source_id or source_id in sources:
            raise ValueError("Source IDs must be unique nonempty strings")
        sources[source_id] = (number, source)

    for section in model["sections"]:
        source_id = section["source_id"]
        number, source = sources[source_id]
        if branded:
            parts.append(f'<section class="finding-group"><h3><a href="#source-{number}">Source {number}: {display(source_id)}</a></h3><dl class="claims">')
        else:
            parts.append(f'<section><h2><a href="#source-{number}">{display(source_id)}</a></h2><dl>')
        for claim in section["claims"]:
            state, value = claim["state"], claim["value"]
            if (claim["source_id"] != source_id or claim["payload_sha256"] != source["payload_sha256"]
                    or not claim["pointer"].startswith("/") or state not in ("unknown", "recorded")
                    or (state == "unknown") != (value is None)
                    or type(value) not in (str, int, bool, type(None))
                    or claim["kind"] != "source_recorded"):
                raise ValueError("Invalid claim or inconsistent source reference")
            unit = f' {display(claim["unit"])}' if claim["unit"] is not None else ""
            if branded:
                parts.append(f'<div class="claim {state}"><dt>{display(claim["label"])}</dt>'
                             f'<dd>{display(value)}{unit}<small>{display(state)} · '
                             f'<a href="#source-{number}">Source {number}</a> · '
                             f'<code>{display(claim["pointer"])}</code></small></dd></div>')
            else:
                parts.append(f'<dt>{display(claim["label"])}</dt><dd>{display(value)}{unit} '
                             f'<small>({display(state)}, <code>{display(claim["pointer"])}</code>)</small></dd>')
        parts.append("</dl></section>")

    if branded:
        parts.append('</section><section class="panel commentary"><h2>Author commentary</h2>')
        if not model["commentary"]:
            parts.append('<p>No commentary provided.</p>')
        else:
            parts.extend(f'<p><strong>{display(note["author"])}</strong> {display(note["text"])}</p>'
                         for note in model["commentary"])
        parts.append('</section><h2>Source register</h2>')
    else:
        parts.append("<h2>Sources</h2>")
    for source_id, (number, source) in sources.items():
        if branded:
            parts.append(f'<section class="source-record" id="source-{number}"><h3>Source {number}: {display(source_id)}</h3><dl>')
        else:
            parts.append(f'<section id="source-{number}"><h3>{display(source_id)}</h3><dl>')
        for field, label in (
            ("record_id", "Record"), ("native_status", "Source status"),
            ("source_created_at", "Source created at"), ("producer", "Producer"),
            ("native_contract", "Contract"), ("payload_sha256", "Payload SHA-256"),
            ("envelope_sha256", "Envelope SHA-256"), ("schema_sha256", "Schema SHA-256"),
            ("validation_level", "Validation level"), ("gaps", "Gaps"),
            ("review_requirements", "Review requirements"), ("provenance_refs", "Provenance"),
        ):
            parts.append(f"<dt>{label}</dt><dd>{display(source[field])}</dd>")
        parts.append("</dl></section>")
    if branded:
        parts.append(f'<footer>PMGate Narrate · Rendering profile: <code>{NARRATE_PROFILE}</code></footer>')
    parts.append("</main></body></html>")
    return ("\n".join(parts) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["render", "build", "verify", "check"])
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path, nargs="?")
    args = parser.parse_args()
    if (args.command == "check") != (args.output is None):
        parser.error("Specify an output path for render, build, and verify only")
    try:
        model = read_json(args.model)[1] if args.command == "render" else build(args.model)
        html = render(model)
        if args.command == "check":
            print(json.dumps({"status": "valid", "html_sha256": sha256(html).hexdigest()}))
        elif args.command == "verify":
            with args.output.open("rb") as report:
                if report.read(len(html) + 1) != html:
                    raise ValueError("Report differs from replay")
            print(json.dumps({"status": "matched", "html_sha256": sha256(html).hexdigest()}))
        else:
            with args.output.open("xb") as output:
                output.write(html)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as error:
        print(f"ReportForge: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
