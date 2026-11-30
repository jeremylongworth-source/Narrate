using System.Diagnostics;
using System.IO;
using System.Text;

namespace ReportForge.Desktop;

internal static class Engine
{
    public static async Task<string> Run(string operation, string definition, string? outputPath = null)
    {
        var script = Path.Combine(AppContext.BaseDirectory, "reportforge.py");
        if (!File.Exists(script))
            throw new InvalidOperationException("Narrate cannot find reportforge.py. Restore or re-extract the full published folder, then reopen Narrate.");

        var start = new ProcessStartInfo
        {
            FileName = Environment.GetEnvironmentVariable("REPORTFORGE_PYTHON") ?? "python",
            UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardOutput = true, RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8
        };
        start.Environment["PYTHONIOENCODING"] = "utf-8";
        foreach (var argument in new[] { "-B", script,
                                         operation, definition })
            start.ArgumentList.Add(argument);
        if (outputPath is not null) start.ArgumentList.Add(outputPath);
        Process process;
        try { process = Process.Start(start) ?? throw new InvalidOperationException("Could not start Python."); }
        catch (System.ComponentModel.Win32Exception error)
        { throw new InvalidOperationException("Install Python or set REPORTFORGE_PYTHON to its executable.", error); }
        using (process)
        {
            var output = process.StandardOutput.ReadToEndAsync();
            var errors = process.StandardError.ReadToEndAsync();
            using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(30));
            try { await process.WaitForExitAsync(timeout.Token); }
            catch (OperationCanceledException)
            {
                try { process.Kill(entireProcessTree: true); }
                catch (InvalidOperationException) { }
                await process.WaitForExitAsync();
                throw new InvalidOperationException("ReportForge timed out.");
            }
            var raw = await output;
            var diagnostics = (await errors).Trim();
            if (process.ExitCode != 0)
                throw new InvalidOperationException(diagnostics.Length == 0 ? $"ReportForge exited {process.ExitCode}." : diagnostics);
            return raw;
        }
    }
}
