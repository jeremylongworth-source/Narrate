# PMGate Narrate

Turn local JSON evidence into standalone HTML reports. Narrate records the source and SHA-256 digest behind each claim and can replay an export against the saved definition.

## Build and launch on Windows

Use the .NET 10 SDK to build. To run the desktop app, install the .NET 10
Desktop Runtime and Python 3.11 or later. Set `REPORTFORGE_PYTHON` to the full path
of the Python executable if it is outside your PATH.

From the repository root, run:

```powershell
dotnet publish desktop/ReportForge.Desktop.csproj -c Release --self-contained false
.\desktop\bin\Release\net10.0-windows\publish\ReportForge.Desktop.exe
```

Keep the files in the published folder together.

Use **Help (F1)** for an offline quick start. Select **Load example** to open
the bundled files. Use **Check setup** to diagnose Python or **Choose Python…**
to select an installed interpreter. The
[Narrate wiki](https://github.com/jeremylongworth-source/Narrate/wiki) covers
additional workflows and command-line examples.

## Try the included example

1. Choose **Open definition** and select [the sample definition](examples/review/definition.json). Keep [its evidence file](examples/review/count.json) in the same folder.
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
