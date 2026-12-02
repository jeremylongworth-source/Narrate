# Reporting methodology

PMGate Narrate turns local JSON evidence into standalone HTML. This document describes the implemented local reporting contract, not an external schema certification or an approval workflow.

## 1. Definition and presentation contract

| Definition version | Rendering profile | Desktop presentation |
|---|---|---|
| `0.2.0` | absent (defaults to `legacy-v1`) or `legacy-v1` | Legacy (historical HTML) |
| `0.2.1` | `evidence-narrative-v1` (required) | Evidence Narrative |

Other combinations are rejected. New desktop drafts use `0.2.1`. Existing definitions retain their supported presentation. Select and apply a new presentation explicitly, then save a new definition in the evidence directory. Do not overwrite the historical definition or HTML. Switching a draft back to Legacy does not reconstruct the original file bytes or guarantee the original digest. Older engines that support only `0.2.0` reject `0.2.1` definitions.

The local engine identifier remains `reportforge-local-json-1`. Required top-level fields are `version`, `execution_allowed` (exactly false), `report_id`, `title`, `as_of`, `commentary` and `sources`. For `0.2.1`, include `render_profile`. A definition can contain one to seven sources. Commentary entries contain `author` and `text`; commentary is not a source-recorded claim. Metadata is supplied by the author or upstream record and is not independently authenticated. The engine performs targeted structural and consistency checks, not exhaustive external JSON Schema validation.

## 2. Evidence source registration

Each source contains `id`, `path`, `payload_sha256`, `record_id`, `native_status`, `source_created_at`, `producer`, `native_contract`, `gaps`, `review_requirements`, `provenance_refs` and `claims`. Source IDs must be unique nonempty strings. Desktop authoring also rejects blank IDs. Use a relative source path resolving within the definition directory. The engine rejects anchored paths or resolved paths outside that directory. Keep the definition and its evidence together.

Definitions and source JSON files are limited to 1 MiB each. The engine decodes UTF-8, rejects duplicate keys and nonstandard JSON constants, and checks SHA-256 of each original payload byte sequence against the supplied pin. A digest does not prove who produced a record or whether its contents are accurate. A change to whitespace or line endings can change a pin; do not normalize evidence when preserving it.

## 3. Claim extraction

Each source contains one to 100 claims. A claim has a `label`, a `pointer`, and an optional `unit`. The pointer starts with `/`; the empty root pointer is not supported. Use `~0` for a literal tilde and `~1` for a slash in a key. Array indices are zero-based, without leading zeros except `0`, and are limited by the implemented index pattern to nine decimal digits. Invalid tilde escapes are rejected. A missing key, out-of-range index or unresolvable traversal yields Unknown. Selected values must be strings, integers, Booleans or null; strings are limited to 10,000 characters. Objects, arrays and floating-point values selected as claims are rejected. Zero, false and empty strings are recorded values, not Unknown. Null and missing values are Unknown. The unit is a supplied label, not an automatic unit conversion or validation. Narrate does not calculate new claim values.

## 4. Model construction and attribution

`build` constructs a report model from the saved definition and pinned JSON. The definition digest is calculated from the original definition bytes. Each claim retains its source ID, payload digest, pointer, value, state (`recorded` or `unknown`), and kind (`source_recorded`). The renderer checks claim attribution, state and supported value types. Source metadata is carried through; locally built models set `validation_level` to `payload_digest_only` and envelope and schema digests to null. Empty metadata lists do not establish that no real-world gaps exist. Author commentary remains distinct from recorded findings.

## 5. Rendering and compatibility

Legacy output retains the historical HTML layout. Evidence Narrative adds inline CSS and artwork, responsive findings, a source register, a visible unreviewed status and print styling. Values and metadata are escaped for HTML display. The generated branded report does not require hosted fonts, scripts or stylesheets. Preserve renderer-specific CSS, artwork, markup, serialization and ordering under the same profile identifier. Any output-changing refinement requires an explicit compatibility decision and a new version/profile as appropriate, with historical replay tests. Do not change the bytes of an existing renderer merely for presentation polish.

## 6. Commands and verification

Run from the repository root. Use new destination filenames for `build` and `render`.

```powershell
python -B reportforge.py check examples/review/definition.json
python -B reportforge.py build examples/review/definition.json report.html
python -B reportforge.py verify examples/review/definition.json report.html
```

`check` rebuilds and renders in memory and returns `valid` with `html_sha256`. `build` creates a new HTML file. `verify` rebuilds from the definition and its pinned sources and compares the complete HTML byte sequence; success returns `matched` with `html_sha256`. A mismatch or handled input/output failure returns exit code 2. Argument errors are also nonzero. Existing output files are not overwritten. `render MODEL.json OUTPUT.html` instead accepts an already constructed model. It checks rendering consistency but does not reopen the underlying definition or evidence; it is not a substitute for source-backed `build`, `check` or `verify`. Do not describe a model-only export as independently verified evidence.

## 7. Review and use

Locally built reports have status `generated_unreviewed` and `execution_allowed: false`. Review source relevance, accuracy, units, missing information, author commentary and decision context before sharing. Matching HTML establishes deterministic agreement with the saved definition and evidence under the selected implementation, not source authenticity, author identity, schema certification, factual truth, legal admissibility or operational approval. A valid digest is not a digital signature. A complete package is not a complete investigation.

## 8. Ecosystem reference workflow

The December 1, 2026 local acceptance run (December 2 UTC) used synthetic inventory data. Flux mapped two rows and accepted one; the other lacked safety stock. Partial export required explicit confirmation. Quantix calculated and replayed the 17-item reorder point for `0007/TEST` (5 items/day, three days, two items safety stock). Narrate used the Flux mapping manifest, Quantix calculation record and Flux request lineage as three local JSON sources; actual on-hand stock remained Unknown. The generated report matched CLI and desktop replay. Dossier then created and verified a package of 13 artifacts and a locally published copy, with matching payloads. This was a file-based workflow using separate applications and acceptance scripts, not automatic orchestration or a production purchasing decision.

Acceptance references (synthetic artifacts retained locally, not distributed as part of this source update):

| Artifact | SHA-256 |
|---|---|
| Original historical HTML | `b4d78a2cffd6266f077402251546f713c1c7d4ff2085fd14f6a99e43f536bf74` |
| Customized historical HTML | `413d0ef1d607a425e62a156fafe7b10f107d9099cb7ed87e21553cb249f8c8da` |
| Integrated HTML | `e754413f9fec68f39ababcfb66a016f368a4cd3a641456d2f9238a74ed8a7e94` |
| Dossier tag manifest | `272f187bee098ebc432825d42dc0ef780405b293ec4c43b6fa9989b49e5aeb04` |

These references identify specific acceptance artifacts, not universal expected digests for a fresh workflow with a different timestamp or definition.

## 9. Testing and maintenance

```powershell
python -B -m unittest test_smoke test_narrate_rendering -v
```

The standalone suite contains 13 tests, including historical LF/CRLF fixtures, profile validation, replay, changed inputs and output, attribution, escaped markup, missing values, unsupported claims and destination preservation. Test new profiles and preserve the historical fixtures. The archive-dependent `test_reportforge.py` is not part of this command; archive parity remains unestablished. Windows desktop build and manual checks are separate from the Python tests. Formal accessibility certification is not claimed.

See [README](../README.md), [contribution guidance](../CONTRIBUTING.md), [security policy](../SECURITY.md) and [publishing checklist](publishing-checklist.md).
