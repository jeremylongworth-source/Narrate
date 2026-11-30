namespace ReportForge.Desktop;

internal static class Engine
{
    public static async Task<string> Run(string operation, string definition, string? outputPath = null)
    {
        var script = PythonRuntime.FindEngine();
        var start = PythonRuntime.CreateStartInfo();
        foreach (var argument in new[] { "-B", script,
                                         operation, definition })
            start.ArgumentList.Add(argument);
        if (outputPath is not null) start.ArgumentList.Add(outputPath);
        using (var process = PythonRuntime.Start(start))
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
