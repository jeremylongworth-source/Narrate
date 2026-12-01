# PMGate Narrate

Turn local JSON evidence into standalone HTML reports. Narrate records the source and SHA-256 digest behind each claim and can replay an export against the saved definition.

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
python -B -m unittest test_smoke -v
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
