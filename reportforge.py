"""Build and render local APP-010 evidence reports as standalone HTML."""

import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys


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
    if (definition["version"] != "0.2.0" or definition["execution_allowed"] is not False
            or not isinstance(definition["sources"], list) or not 1 <= len(definition["sources"]) <= 7):
        raise ValueError("Expected a local v0.2.0 definition with one to seven sources")
    model = {key: definition[key] for key in ("version", "report_id", "title", "as_of", "commentary")}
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
    if model["version"] != "0.2.0" or model["status"] != "generated_unreviewed" or model["execution_allowed"] is not False:
        raise ValueError("Expected an unreviewed, non-executable v0.2.0 report model")

    def display(value):
        if value is None:
            return "Unknown"
        if isinstance(value, (dict, list, bool)):
            value = json.dumps(value, ensure_ascii=False, sort_keys=True)
        return escape(str(value))

    title = display(model["title"])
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
            parts.append(f'<dt>{display(claim["label"])}</dt><dd>{display(value)}{unit} '
                         f'<small>({display(state)}, <code>{display(claim["pointer"])}</code>)</small></dd>')
        parts.append("</dl></section>")

    parts.append("<h2>Sources</h2>")
    for source_id, (number, source) in sources.items():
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
