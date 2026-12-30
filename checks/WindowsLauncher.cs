// This bootstrap targets the Windows .NET Framework. GUI use does not require the .NET SDK.
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;
using System.Windows.Forms;

[assembly: AssemblyTitle("Pathfinder Toolkit")]
[assembly: AssemblyCompany("NikitaLozinsky")]
[assembly: AssemblyProduct("Pathfinder Toolkit")]
[assembly: AssemblyVersion("0.15.0.0")]

static class Launcher
{
    // CommandLineToArgvW quoting, including a path ending in a backslash.
    static void Append(StringBuilder line, string value)
    {
        line.Append(" \"");
        int slashes = 0;
        foreach (char c in value)
        {
            if (c == '\\') { slashes++; continue; }
            line.Append('\\', c == '"' ? 2 * slashes + 1 : slashes);
            line.Append(c);
            slashes = 0;
        }
        line.Append('\\', 2 * slashes).Append('"');
    }

    [STAThread]
    static int Main(string[] args)
    {
        string root = AppDomain.CurrentDomain.BaseDirectory;
#if CONSOLE
        string exe = "python.exe";
        var command = new StringBuilder("-X utf8 -B -m desktop --cli");
#else
        string exe = "pythonw.exe";
        var command = new StringBuilder("-X utf8 -B -m desktop");
#endif
        try
        {
            foreach (string arg in args) Append(command, arg);
            string runtime = Path.Combine(root, "runtime");
            foreach (string file in new[] { "runtime/" + exe, "runtime/python313.dll", "runtime/python313.zip",
                "runtime/python313._pth", "src/Metadata/desktop.pyc" })
                if (!File.Exists(Path.Combine(root, file)))
                    throw new FileNotFoundException("Missing " + file + ". Extract the entire ZIP to a writable folder.");
            var info = new ProcessStartInfo(Path.Combine(runtime, exe), command.ToString());
            info.UseShellExecute = false;
            // Leave an installed SDK first for mod builds. Offline checks can use the private runtime.
            info.EnvironmentVariables["PATH"] += Path.PathSeparator + Path.Combine(runtime, "dotnet");
            info.EnvironmentVariables["TCL_LIBRARY"] = Path.Combine(runtime, "tcl", "tcl8.6");
            info.EnvironmentVariables["TK_LIBRARY"] = Path.Combine(runtime, "tcl", "tk8.6");
            using (var process = Process.Start(info))
            {
                process.WaitForExit();
                return process.ExitCode;
            }
        }
        catch (Exception error)
        {
#if CONSOLE
            Console.Error.WriteLine(error.Message);
#else
            MessageBox.Show(error.Message, "Pathfinder Toolkit", MessageBoxButtons.OK, MessageBoxIcon.Error);
#endif
            return 1;
        }
    }
}
