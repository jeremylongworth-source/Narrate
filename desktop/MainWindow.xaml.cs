using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Automation.Peers;
using System.Windows.Input;
using Microsoft.Win32;

namespace ReportForge.Desktop;

public partial class MainWindow : Window
{
    private async void ShowHelp(object sender, ExecutedRoutedEventArgs e)
    {
        if (new HelpWindow(canChangePython: !operationRunning) { Owner = this }.ShowDialog() != true) return;
        if (operationRunning)
        {
            Announce("Wait for the current operation to finish before loading the example.");
            Status.Focus();
            return;
        }

        if (CanDiscard()) await LoadDefinition(HelpWindow.ExamplePath);
    }

    private void FocusStatusOnF6(object sender, KeyEventArgs e)
    {
        if (e.Key == Key.F6 && Keyboard.Modifiers == ModifierKeys.None)
            e.Handled = Status.Focus();
    }

    private const int Limit = 1048576;
    private static readonly JsonSerializerOptions Pretty = new() { WriteIndented = true };
    private string? definitionPath;
    private string? root;
    private string? savedText;
    private (string Definition, string Html)? lastExport;

    private bool operationRunning;
    private int currentPresentation = -1;

    public MainWindow()
    {
        InitializeComponent();
        Closing += (_, args) =>
        {
            if (!operationRunning)
            {
                args.Cancel = !CanDiscard();
                return;
            }
            args.Cancel = true;
            Announce("Narrate is still working. Wait for the operation to finish before closing.");
        };
        Announce("Open a definition or choose a folder for a new draft.");
    }

    private void NewDraft(object sender, RoutedEventArgs e)
    {
        if (!CanDiscard()) return;
        var dialog = new OpenFolderDialog { Title = "Select the folder containing your evidence" };
        if (dialog.ShowDialog(this) != true) return;
        root = dialog.FolderName;
        definitionPath = null;
        savedText = null;
        Definition.Text = new JsonObject
        {
            ["version"] = "0.2.1", ["render_profile"] = "evidence-narrative-v1",
            ["execution_allowed"] = false, ["report_id"] = "local-report",
            ["title"] = "Local evidence review", ["as_of"] = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ"),
            ["commentary"] = new JsonArray(), ["sources"] = new JsonArray()
        }.ToJsonString(Pretty);
        UpdateDefinitionLocation();
        UpdateSources(Parse());
        ClearEntryFields();
        Announce("Draft created. Add a source and claim, then save the definition.");
    }

    private async void OpenDefinition(object sender, RoutedEventArgs e)
    {
        if (!CanDiscard()) return;
        var path = Pick("Open a report definition", "JSON files (*.json)|*.json");
        if (path is not null) await LoadDefinition(path);
    }

    private Task LoadDefinition(string path) => Execute(async () =>
    {
        var raw = await ReadBounded(path);
        var json = new UTF8Encoding(false, true).GetString(raw);
        var document = JsonNode.Parse(json)!.AsObject();
        var sources = SourceOptions(document);
        root = Path.GetDirectoryName(path)!;
        definitionPath = path;
        Definition.Text = savedText = json;
        UpdateDefinitionLocation();
        SetSources(sources);
        ClearEntryFields();
        Announce("Definition loaded.");
    });

    private async void SaveDefinition(object sender, RoutedEventArgs e) => await Execute(async () =>
    {
        RequireAppliedTitle();
        RequireAppliedPresentation();
        var folder = RequireRoot();
        var sources = SourceOptions(Parse());
        var content = Definition.Text;
        var bytes = Encoding.UTF8.GetBytes(content);
        if (bytes.Length > Limit) throw new InvalidOperationException("Definition exceeds 1 MiB.");
        var filename = PickNew("Save a new definition", "JSON files (*.json)|*.json", ".json", folder);
        if (filename is null) return;
        if (!string.Equals(Path.GetDirectoryName(filename), folder, StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Save inside the definition folder so source paths stay valid.");
        await using (var output = new FileStream(filename, FileMode.CreateNew, FileAccess.Write))
            await output.WriteAsync(bytes);
        definitionPath = filename;
        savedText = content;
        SetSources(sources, Sources.SelectedValue as string);
        UpdateDefinitionLocation();
        Announce("Definition saved. Preview, export, and verification use this exact file.");
    });

    private async void SetTitle(object sender, RoutedEventArgs e) => await Execute(() =>
    {
        var title = NewTitle.Text.Trim();
        if (title.Length == 0)
            throw new InvalidOperationException("Enter a report title.");
        var document = Parse();
        document["title"] = title;
        SetDraft(document, Sources.SelectedValue as string);
        NewTitle.Clear();
        Announce($"Report title set to {title}. Save the definition to keep the change.");
        return Task.CompletedTask;
    });

    private static int PresentationIndex(JsonObject document)
    {
        var version = document["version"]?.GetValue<string>();
        var profile = document.ContainsKey("render_profile")
            ? document["render_profile"]?.GetValue<string>() : "legacy-v1";
        if (version == "0.2.1" && profile == "evidence-narrative-v1") return 0;
        if (version == "0.2.0" && profile == "legacy-v1") return 1;
        throw new InvalidOperationException("Unsupported report version or presentation profile.");
    }

    private void SyncPresentation(bool reset = false)
    {
        if (PresentationChoice is null || PresentationStatus is null) return;
        int index = -1;
        if (root is not null && Definition.Text.Length <= Limit)
        {
            try { index = PresentationIndex(Parse()); }
            catch (Exception error) when (error is JsonException or InvalidOperationException or ArgumentException) { }
        }
        if (reset || index != currentPresentation || index < 0)
            PresentationChoice.SelectedIndex = index;
        currentPresentation = index;
        PresentationStatus.Text = index switch
        {
            0 => "Current draft: Evidence Narrative. Save a new definition after changing presentation.",
            1 => "Current draft: Legacy. Historical exports retain their original presentation.",
            _ => "No supported presentation in the current definition. Open or correct the definition."
        };
    }

    private bool HasUnappliedPresentation() => currentPresentation >= 0 &&
        PresentationChoice.SelectedIndex != currentPresentation;

    private void RequireAppliedPresentation()
    {
        if (currentPresentation < 0)
            throw new InvalidOperationException("Open or correct the definition before continuing.");
        if (HasUnappliedPresentation())
            throw new InvalidOperationException("Apply the selected presentation or select the current presentation before continuing.");
    }

    private async void ApplyPresentation(object sender, RoutedEventArgs e) => await Execute(() =>
    {
        RequireRoot();
        var document = Parse();
        var existing = PresentationIndex(document);
        var selected = PresentationChoice.SelectedIndex;
        if (selected != 0 && selected != 1)
            throw new InvalidOperationException("Choose a supported report presentation.");
        if (selected == existing)
        {
            Announce("The selected presentation is already applied. Definition unchanged.");
            return Task.CompletedTask;
        }
        _ = SourceOptions(document);
        if (selected == 0)
        {
            document["version"] = "0.2.1";
            document["render_profile"] = "evidence-narrative-v1";
        }
        else
        {
            document["version"] = "0.2.0";
            document.Remove("render_profile");
        }
        SetDraft(document, Sources.SelectedValue as string);
        Announce("Presentation applied to the draft. Save a new definition before preview, export or verification. Earlier files are unchanged.");
        return Task.CompletedTask;
    });

    private async void AddSource(object sender, RoutedEventArgs e) => await Execute(async () =>
    {
        var folder = RequireRoot();
        var path = Pick("Add JSON evidence", "JSON files (*.json)|*.json", folder);
        if (path is null) return;
        var relative = Path.GetRelativePath(folder, path);
        if (Path.IsPathRooted(relative) || relative.Split(Path.DirectorySeparatorChar)[0] == "..")
            throw new InvalidOperationException("Select a JSON file inside the definition folder.");
        var raw = await ReadBounded(path);
        using var parsed = JsonDocument.Parse(raw);
        var document = Parse();
        var sources = document["sources"]!.AsArray();
        if (sources.Count >= 7) throw new InvalidOperationException("A definition supports up to seven sources.");
        int next = 1;
        var options = SourceOptions(document);
        while (options.Any(option => option.Id == $"source-{next}")) next++;
        var id = $"source-{next}";
        sources.Add(new JsonObject
        {
            ["id"] = id, ["path"] = relative.Replace(Path.DirectorySeparatorChar, '/'),
            ["payload_sha256"] = Convert.ToHexStringLower(SHA256.HashData(raw)),
            ["record_id"] = Path.GetFileNameWithoutExtension(path), ["native_status"] = "local record",
            ["source_created_at"] = null, ["producer"] = new JsonObject(), ["native_contract"] = new JsonObject(),
            ["gaps"] = new JsonArray(), ["review_requirements"] = new JsonArray(),
            ["provenance_refs"] = new JsonArray(JsonValue.Create(relative)), ["claims"] = new JsonArray()
        });
        SetDraft(document, id);
        Announce($"Source {id} added and pinned. Enter a claim label and JSON Pointer, then choose Add claim.");
    });

    private async void AddClaim(object sender, RoutedEventArgs e)
    {
        var added = false;
        await Execute(() =>
        {
            var id = Sources.SelectedValue as string ?? throw new InvalidOperationException("Choose a source for the claim.");
            var document = Parse();
            if (!SourceOptions(document).Any(option => option.Id == id))
                throw new InvalidOperationException("The selected source ID changed. Refresh the source list, then choose a source for this claim.");
            var source = document["sources"]!.AsArray().Single(node => node?["id"]?.GetValue<string>() == id)!;
            var label = ClaimLabel.Text.Trim();
            var pointer = Pointer.Text.Trim();
            if (label.Length == 0 || !pointer.StartsWith('/'))
                throw new InvalidOperationException("Enter a label and a JSON Pointer starting with /.");
            if (Regex.IsMatch(pointer, "~(?![01])"))
                throw new InvalidOperationException("Use ~0 for a literal tilde and ~1 for a slash inside a JSON Pointer segment.");
            var claims = source["claims"]!.AsArray();
            if (claims.Count >= 100) throw new InvalidOperationException("A source supports up to 100 claims.");
            var claim = new JsonObject { ["label"] = label, ["pointer"] = pointer };
            if (!string.IsNullOrWhiteSpace(Unit.Text)) claim["unit"] = Unit.Text.Trim();
            claims.Add(claim);
            SetDraft(document, id);
            ClaimLabel.Clear();
            Pointer.Clear();
            Unit.Clear();
            added = true;
            Announce("Claim added. Missing or null values appear as Unknown in the report.");
            return Task.CompletedTask;
        });
        if (added && IsActive) ClaimLabel.Focus();
    }

    private async void AddComment(object sender, RoutedEventArgs e) => await Execute(() =>
    {
        if (string.IsNullOrWhiteSpace(Author.Text) || string.IsNullOrWhiteSpace(Comment.Text))
            throw new InvalidOperationException("Enter an author and commentary.");
        var document = Parse();
        document["commentary"]!.AsArray().Add(new JsonObject
            { ["author"] = Author.Text.Trim(), ["text"] = Comment.Text.Trim() });
        SetDraft(document, Sources.SelectedValue as string);
        Author.Clear();
        Comment.Clear();
        Announce("Commentary added.");
        return Task.CompletedTask;
    });

    private async void RefreshSources(object sender, RoutedEventArgs e) => await Execute(() =>
    {
        UpdateSources(Parse());
        Announce("Source list refreshed from the draft.");
        return Task.CompletedTask;
    });

    private async void CheckDefinition(object sender, RoutedEventArgs e) => await Execute(async () =>
    {
        RequireFinishedEntries();
        var definition = await RequireSaved();
        Announce("Checking the definition and evidence…");
        using var result = JsonDocument.Parse(await Engine.Run("check", definition));
        Announce($"Definition and source digests validated. HTML SHA-256 {result.RootElement.GetProperty("html_sha256").GetString()}.");
    });

    private async void Preview(object sender, RoutedEventArgs e) => await Execute(async () =>
    {
        RequireFinishedEntries();
        var definition = await RequireSaved();
        var directory = Directory.CreateTempSubdirectory("reportforge-preview-");
        var html = Path.Combine(directory.FullName, "preview.html");
        Announce("Building the report preview…");
        await Engine.Run("build", definition, html);
        Process.Start(new ProcessStartInfo(html) { UseShellExecute = true })?.Dispose();
        Announce("Preview opened in the default browser. Review Unknown values and limitations before export.");
    });

    private async void Export(object sender, RoutedEventArgs e) => await Execute(async () =>
    {
        RequireFinishedEntries();
        var definition = await RequireSaved();
        var folder = definition == HelpWindow.ExamplePath
            ? Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments)
            : RequireRoot();
        var html = PickNew("Export standalone HTML", "HTML files (*.html)|*.html", ".html", folder,
            Path.GetFileNameWithoutExtension(definition) + ".html");
        if (html is null) return;
        Announce("Exporting the HTML report…");
        await Engine.Run("build", definition, html);
        lastExport = (definition, html);
        Announce($"HTML exported to {html}.");
    });

    private async void Verify(object sender, RoutedEventArgs e) => await Execute(async () =>
    {
        RequireFinishedEntries();
        var definition = await RequireSaved();
        var recent = lastExport is { } export && export.Definition == definition && File.Exists(export.Html)
            ? export.Html : null;
        var html = Pick("Verify an existing HTML report", "HTML files (*.html)|*.html",
            recent is null ? RequireRoot() : Path.GetDirectoryName(recent), Path.GetFileName(recent));
        if (html is null) return;
        Announce("Verifying the HTML report…");
        string verification;
        try { verification = await Engine.Run("verify", definition, html); }
        catch (Exception error)
        {
            throw new InvalidOperationException($"Verification failed for {Path.GetFileName(html)} against {Path.GetFileName(definition)}: {error.Message}", error);
        }
        using var result = JsonDocument.Parse(verification);
        Announce($"Report matched: {Path.GetFileName(html)}. SHA-256 {result.RootElement.GetProperty("html_sha256").GetString()}.");
    });

    private async Task<string> RequireSaved()
    {
        var path = definitionPath;
        var text = savedText;
        if (path is null || text != Definition.Text)
            throw new InvalidOperationException("Save the current definition before running this operation.");
        if (!(await ReadBounded(path)).AsSpan().SequenceEqual(Encoding.UTF8.GetBytes(text!)))
            throw new InvalidOperationException("The saved definition changed outside the app. Reopen the file.");
        return path;
    }

    private static async Task<byte[]> ReadBounded(string path)
    {
        await using var input = File.OpenRead(path);
        var buffer = new byte[Limit + 1];
        var count = await input.ReadAtLeastAsync(buffer, buffer.Length, false);
        if (count > Limit) throw new InvalidOperationException("JSON input exceeds 1 MiB.");
        return buffer[..count];
    }

    private void DefinitionChanged(object sender, System.Windows.Controls.TextChangedEventArgs e)
    {
        UpdateDefinitionLocation();
        SyncPresentation();
    }

    private void UpdateDefinitionLocation()
    {
        if (root is null) return;
        var location = definitionPath ?? root;
        DefinitionLocation.Text = Definition.Text == savedText ? location : $"Unsaved changes · {location}";
    }

    private bool HasUnfinishedEntries() =>
        ClaimLabel.Text.Length != 0 || Pointer.Text.Length != 0 || Unit.Text.Length != 0 ||
        Author.Text.Length != 0 || Comment.Text.Length != 0;

    private void RequireAppliedTitle()
    {
        if (NewTitle.Text.Length != 0)
            throw new InvalidOperationException("Set or clear the new report title, then try again.");
    }

    private void RequireFinishedEntries()
    {
        RequireAppliedTitle();
        RequireAppliedPresentation();
        if (HasUnfinishedEntries())
            throw new InvalidOperationException("Add or clear the unfinished claim or commentary, then try again.");
    }

    private bool CanDiscard() => (Definition.Text == (savedText ?? "") && !HasUnfinishedEntries() && NewTitle.Text.Length == 0 && !HasUnappliedPresentation()) ||
        MessageBox.Show(this, "Discard unsaved definition changes or unfinished entries?", Title, MessageBoxButton.YesNo,
                        MessageBoxImage.Question, MessageBoxResult.No) == MessageBoxResult.Yes;

    private void ClearEntryFields()
    {
        NewTitle.Clear();
        ClaimLabel.Clear();
        Pointer.Clear();
        Unit.Clear();
        Author.Clear();
        Comment.Clear();
        SyncPresentation(reset: true);
    }

    private JsonObject Parse() => JsonNode.Parse(Definition.Text)?.AsObject() ??
        throw new InvalidOperationException("Open or create a report definition first.");

    private string RequireRoot() => root ?? throw new InvalidOperationException("Open or create a report definition first.");

    private sealed record SourceOption(string Id, string Label)
    {
        public override string ToString() => Label;
    }

    private static SourceOption[] SourceOptions(JsonObject document)
    {
        if (document["sources"] is not JsonArray sources)
            throw new InvalidOperationException("The definition must contain a sources array.");
        var options = new List<SourceOption>();
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var source in sources)
        {
            if (source is not JsonObject entry || entry["id"] is not JsonValue id ||
                !id.TryGetValue<string>(out var name) || string.IsNullOrWhiteSpace(name) || !seen.Add(name))
                throw new InvalidOperationException("Each source needs a unique, nonblank ID.");
            var label = entry["path"] is JsonValue pathValue &&
                pathValue.TryGetValue<string>(out var path) && !string.IsNullOrWhiteSpace(path)
                ? $"{name} · {path}" : name;
            options.Add(new SourceOption(name, label));
        }
        return options.ToArray();
    }

    private void SetSources(SourceOption[] options, string? selected = null)
    {
        Sources.ItemsSource = options;
        Sources.SelectedValue = selected;
        if (Sources.SelectedIndex < 0 && options.Length != 0) Sources.SelectedIndex = 0;
    }

    private void UpdateSources(JsonObject document) => SetSources(SourceOptions(document), Sources.SelectedValue as string);

    private void SetDraft(JsonObject document, string? selected)
    {
        Definition.Text = document.ToJsonString(Pretty);
        SetSources(SourceOptions(document), selected);
    }

    private string? Pick(string title, string filter, string? folder = null, string? filename = null)
    {
        var dialog = new OpenFileDialog { Title = title, Filter = filter,
            InitialDirectory = folder ?? "", FileName = filename ?? "" };
        return dialog.ShowDialog(this) == true ? dialog.FileName : null;
    }

    private string? PickNew(string title, string filter, string extension, string folder, string? filename = null)
    {
        var dialog = new SaveFileDialog { Title = title, Filter = filter, DefaultExt = extension,
            AddExtension = true, OverwritePrompt = false, InitialDirectory = folder, FileName = filename ?? "" };
        return dialog.ShowDialog(this) == true ? dialog.FileName : null;
    }

    private async Task Execute(Func<Task> operation)
    {
        operationRunning = true;
        var focused = System.Windows.Input.Keyboard.FocusedElement as UIElement;
        Actions.IsEnabled = Workspace.IsEnabled = false;
        try { await operation(); }
        catch (Exception error) { Announce(error.Message); }
        finally
        {
            operationRunning = false;
            Actions.IsEnabled = Workspace.IsEnabled = true;
            if (IsActive && focused is { IsEnabled: true, IsVisible: true }) focused.Focus();
        }
    }

    private void Announce(string message)
    {
        Status.Text = message;
        // Let the operation restore keyboard focus before notifying the screen reader.
        _ = Dispatcher.InvokeAsync(() =>
        {
            if (Status.Text == message)
                UIElementAutomationPeer.CreatePeerForElement(Status)?.RaiseAutomationEvent(AutomationEvents.LiveRegionChanged);
        }, System.Windows.Threading.DispatcherPriority.Background);
    }
}
