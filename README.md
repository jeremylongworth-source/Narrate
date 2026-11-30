# PMGate Narrate

Build standalone HTML reports from local JSON evidence. Narrate pins source files by SHA-256, records the evidence behind each claim, and verifies HTML by regenerating it from the saved definition.

## Windows desktop

Build from the repository root with the .NET 10 SDK:

```powershell
dotnet publish desktop/ReportForge.Desktop.csproj -c Release --self-contained false
.\desktop\bin\Release\net10.0-windows\publish\ReportForge.Desktop.exe
```

Keep the published folder together. The target machine needs the .NET 10
Desktop Runtime and Python 3.11 or later. Set `REPORTFORGE_PYTHON` if you need
to select a specific Python executable.

Open `examples/review/definition.json`. Choose **Export HTML**, then **Verify HTML** to replay the export. The example shows 17 observed items and an unknown expected count. To change the title, use **Set title** and save a new definition beside the evidence before exporting.

## Command line

```powershell
python -B reportforge.py check examples/review/definition.json
python -B reportforge.py build examples/review/definition.json report.html
python -B reportforge.py verify examples/review/definition.json report.html
```

Keep the definition and evidence in their original relative layout. A matched replay confirms the HTML agrees with the definition and pinned sources. It provides no independent review of the claims.

## Tests

Run the tests that use synthetic inputs from a fresh checkout:

```powershell
python -B -m unittest test_smoke -v
```

The public repository includes synthetic examples. The optional archive
parity checks require separately supplied research fixtures.

## License

[MIT](LICENSE)
