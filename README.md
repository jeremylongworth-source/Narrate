# PMGate Narrate

![PMGate Narrate. Turn evidence into understanding.](assets/branding/narrate/promotion/narrate-readme-1280x320.png)

Turn local JSON evidence into standalone HTML reports. Narrate records the source and SHA-256 digest behind each claim and can replay an export against the saved definition.

## Application overview

PMGate Narrate is an open-source desktop application for evidence-based reporting, traceable source claims and reproducible standalone HTML reports.

**Windows | Python 3.11+ | .NET 10 | MIT License**

![Narrate displaying a branded inventory report generated from Flux and Quantix evidence.](assets/branding/narrate/screenshots/03-branded-inventory-report.png)

## Core capabilities

- Import local JSON evidence and pin the original payload bytes with SHA-256.
- Select claims using JSON Pointers and retain source references.
- Display missing or null values as Unknown, without inventing values.
- Keep author commentary separate from recorded findings.
- Generate self-contained, responsive HTML with print-specific styling.
- Validate definitions and compare saved HTML with deterministic replay.
- Preserve historical report rendering using the Legacy presentation.

## Application workflow

1. **Prepare:** Open or create a definition and add local JSON evidence.
2. **Author:** Select claims, enter a title and add optional commentary.
3. **Present:** Choose a report presentation and apply it explicitly if changing profiles.
4. **Save:** Save a new definition in the same evidence directory.
5. **Export:** Check the definition, preview the report and export to a new HTML file.
6. **Verify:** Select the corresponding saved definition and exported HTML for replay.

![Narrate desktop showing a validated report definition.](assets/branding/narrate/screenshots/01-report-authoring.png)

## Versioned report presentation

| Definition version | Presentation | Rendering profile |
|---|---|---|
| `0.2.0` | Legacy (historical HTML) | `legacy-v1` (compatibility behavior) |
| `0.2.1` | Evidence Narrative | `evidence-narrative-v1` |

New desktop drafts use Evidence Narrative. Existing historical definitions retain their original rendering behavior. To change a report presentation, select it, choose **Apply presentation**, and save a new definition beside the same evidence. Keep the original definition and HTML together for historical replay. A new definition may have a different digest even if the selected presentation is unchanged.

## PMGate ecosystem integration

Narrate operates independently with local JSON evidence. A synthetic inventory reference workflow has also been demonstrated across all four PMGate applications:

1. [Flux](https://github.com/jeremylongworth-source/Flux) maps two inventory rows, accepts one and excludes one with missing safety stock.
2. [Quantix](https://github.com/jeremylongworth-source/Quantix) calculates and replays the accepted record's 17-item reorder point.
3. Narrate builds and verifies a report from the mapping manifest, calculation record and request lineage.
4. [Dossier](https://github.com/jeremylongworth-source/Dossier) packages 13 artifacts, including the report and acceptance manifest, and verifies both the original and locally published evidence packages.

![Recorded findings showing the 17-item reorder point, Unknown on-hand stock and request lineage.](assets/branding/narrate/screenshots/07-ecosystem-integration.png)

The demonstrated integration is a file-based workflow, not automatic cross-application orchestration. It uses synthetic data and does not authorize inventory purchases or other operational actions.

## Application screenshots

- [Report authoring](assets/branding/narrate/screenshots/01-report-authoring.png)
- [Presentation selection](assets/branding/narrate/screenshots/02-presentation-selection.png)
- [Branded inventory report](assets/branding/narrate/screenshots/03-branded-inventory-report.png)
- [Source attribution](assets/branding/narrate/screenshots/04-source-attribution.png)
- [Verified report](assets/branding/narrate/screenshots/05-verified-report.png)
- [Historical compatibility](assets/branding/narrate/screenshots/06-historical-compatibility.png)
- [Ecosystem integration](assets/branding/narrate/screenshots/07-ecosystem-integration.png)

See the [screenshot provenance notes](assets/branding/narrate/screenshots/README.md) for capture processing and limitations.

## Verification and limitations

See the [reporting methodology](docs/reporting-methodology.md) for the definition contract, claim extraction, rendering compatibility and verification boundaries.

A successful replay establishes consistency between the saved definition, pinned evidence and selected rendering implementation. It does not establish source authenticity, factual accuracy, author identity or approval to execute a decision. Reports remain generated and unreviewed; human review is required. Source metadata is recorded as supplied, and payload digest validation is not independent validation of an upstream schema or evidence envelope.

## Run from a Windows ZIP

If you received a Windows ZIP, choose **Extract All** and keep the files
together. Open the extracted folder and launch **ReportForge.Desktop.exe**.
Follow `Start here.txt` for setup. The app uses Python 3.11 or later.
ZIPs that omit the .NET runtime require the .NET 10 Desktop Runtime.

## Build from source

Use the .NET 10 SDK to build. The folder produced by these commands uses
the .NET 10 Desktop Runtime and Python 3.11 or later.

Run these commands from the repository root.

```powershell
dotnet publish desktop/ReportForge.Desktop.csproj -c Release --self-contained false
.\desktop\bin\Release\net10.0-windows\publish\ReportForge.Desktop.exe
```

Keep the files in the published folder together.

## Help and examples

Press **F1** to open Help. **Load example** opens the bundled sample.
Use **Check setup** to check Python or **Choose Python…** to select an
installed interpreter. Press **F6** to focus the latest status message.

[Setup and troubleshooting](https://github.com/jeremylongworth-source/Narrate/wiki/Getting-Started) ·
[Common use cases](https://github.com/jeremylongworth-source/Narrate/wiki/Common-Use-Cases) ·
[Keyboard and accessibility](https://github.com/jeremylongworth-source/Narrate/wiki/Keyboard-and-Accessibility)

## Try the included example

1. In **Help (F1)**, choose **Load example**. To browse manually, open [the sample definition](examples/review/definition.json) with [its evidence file](examples/review/count.json) beside it.
2. Choose **Export HTML** and select a new filename. The report shows **17 observed items** and an **Unknown** expected count.
3. Choose **Verify HTML**, select the export, and confirm **Report matched**.

To customize the title, enter it in **New report title**, choose **Set title**, and save a new definition beside the evidence before exporting.

## Run from the command line

```powershell
python -B reportforge.py check examples/review/definition.json
python -B reportforge.py build examples/review/definition.json report.html
python -B reportforge.py verify examples/review/definition.json report.html
```

A matched replay confirms that the HTML agrees with the saved definition and its pinned evidence. Review the claims before sharing the report.

## Run the tests

```powershell
python -B -m unittest test_smoke test_narrate_rendering -v
```

The commands above use the included source or synthetic data. Archive-backed test fixtures are maintained separately.

## License

[MIT](LICENSE)

## Project and community

PMGate Narrate is part of the [PMGate ecosystem](https://pmgate.ai/). The documented desktop workflow targets Windows; other platform support is not claimed here. See the installation and testing instructions above for prerequisites and verification.

- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Code of conduct](CODE_OF_CONDUCT.md)
- [Changelog](CHANGELOG.md)
- [Report an issue](https://github.com/jeremylongworth-source/Narrate/issues)

## Support development

If PMGate Narrate is useful to you, consider [sponsoring development on GitHub](https://github.com/sponsors/jeremylongworth-source).
