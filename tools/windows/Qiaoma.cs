// Built with the .NET Framework compiler included in Windows 10 and 11.
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;

[assembly: AssemblyTitle("敲码")]
[assembly: AssemblyProduct("Qiaoma")]
[assembly: AssemblyDescription("在终端里手敲 Python 代码学习")]

internal static class Qiaoma
{
    // ProcessStartInfo in .NET Framework accepts only a single command line.
    // Escape backslashes before a quote, including the closing quote.
    private static string Quote(string value)
    {
        StringBuilder result = new StringBuilder("\"");
        int slashes = 0;
        foreach (char c in value)
        {
            if (c == '\\')
            {
                slashes++;
                continue;
            }
            result.Append('\\', c == '"' ? 2 * slashes + 1 : slashes).Append(c);
            slashes = 0;
        }
        return result.Append('\\', 2 * slashes).Append('"').ToString();
    }

    private static int Main(string[] args)
    {
        string python = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, @"runtime\python.exe");
        string command = "-I -X utf8 -m qiaoma " + String.Join(" ", Array.ConvertAll<string, string>(args, Quote));
        int status = 1;
        try
        {
            // Share the caller's console and working directory. Do not invoke cmd.exe.
            ProcessStartInfo start = new ProcessStartInfo(python, command);
            start.UseShellExecute = false;
            using (Process child = Process.Start(start))
            {
                child.WaitForExit();
                status = child.ExitCode;
            }
        }
        catch (System.ComponentModel.Win32Exception error)
        {
            Console.Error.WriteLine("无法启动敲码，请先完整解压，保留 runtime 文件夹。");
            Console.Error.WriteLine(error.Message);
        }
        if (status != 0 && args.Length == 0)
        {
            Console.Error.WriteLine("启动失败。按回车键关闭窗口。");
            Console.ReadLine();
        }
        return status;
    }
}
