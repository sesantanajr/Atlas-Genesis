// Atlas Genesis launchers for Windows, compiled by build.ps1 with the C#
// compiler that ships with the .NET Framework 4.x (present on Windows 10/11).
//
//   GUI     -> AtlasGenesis.exe : starts  runtime\pythonw.exe -m atlas_desktop  and exits.
//   CONSOLE -> bin\atlas.exe    : runs    runtime\python.exe  -m atlas_desktop.cli  in the
//                                 same console and returns its exit code.
//
// The launchers only locate the bundled Python next to themselves and pass the
// arguments through unchanged: no shell, no PATH lookup, no other program.
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;

[assembly: AssemblyTitle("Atlas Genesis")]
[assembly: AssemblyProduct("Atlas Genesis")]
[assembly: AssemblyDescription("Atlas Genesis - Universal Adaptive Intelligence")]
[assembly: AssemblyVersion(AtlasLauncher.Version)]
[assembly: AssemblyFileVersion(AtlasLauncher.Version)]

static class AtlasLauncher
{
    public const string Version = "0.2.0.0";

    static string Root()
    {
        string here = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
        // bin\atlas.exe lives one folder below the install root.
        if (File.Exists(Path.Combine(here, "runtime", "python.exe"))) return here;
        return Path.GetDirectoryName(here);
    }

    // Everything after the program name, exactly as typed.
    static string ArgumentTail()
    {
        string line = Environment.CommandLine.TrimStart();
        int i;
        if (line.StartsWith("\""))
        {
            i = line.IndexOf('"', 1);
            i = i < 0 ? line.Length : i + 1;
        }
        else
        {
            i = line.IndexOf(' ');
            if (i < 0) i = line.Length;
        }
        return line.Substring(i).Trim();
    }

    static int Main()
    {
        string root = Root();
        var psi = new ProcessStartInfo();
#if GUI
        psi.FileName = Path.Combine(root, "runtime", "pythonw.exe");
        psi.Arguments = "-m atlas_desktop " + ArgumentTail();
#else
        psi.FileName = Path.Combine(root, "runtime", "python.exe");
        psi.Arguments = "-m atlas_desktop.cli " + ArgumentTail();
#endif
        psi.UseShellExecute = false;
        psi.WorkingDirectory = root;
        psi.EnvironmentVariables["PYTHONDONTWRITEBYTECODE"] = "1";
        psi.EnvironmentVariables["PYTHONUTF8"] = "1";
        psi.EnvironmentVariables.Remove("PYTHONHOME");
        psi.EnvironmentVariables.Remove("PYTHONPATH");
        try
        {
            using (Process p = Process.Start(psi))
            {
#if GUI
                return 0;
#else
                p.WaitForExit();
                return p.ExitCode;
#endif
            }
        }
        catch (Exception e)
        {
#if GUI
            System.Windows.Forms.MessageBox.Show("Atlas Genesis could not start:\n" + e.Message,
                "Atlas Genesis", System.Windows.Forms.MessageBoxButtons.OK,
                System.Windows.Forms.MessageBoxIcon.Error);
#else
            Console.Error.WriteLine("atlas: could not start the bundled Python: " + e.Message);
#endif
            return 1;
        }
    }
}
