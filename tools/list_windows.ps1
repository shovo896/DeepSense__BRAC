param()
$ErrorActionPreference = "Stop"
$code = @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class W {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out int pid);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  public static List<string> List() {
    var res = new List<string>();
    IntPtr fg = GetForegroundWindow();
    EnumWindows((h, l) => {
      if (!IsWindowVisible(h)) return true;
      var sb = new StringBuilder(512);
      GetWindowTextW(h, sb, 512);
      string t = sb.ToString();
      if (t.Length == 0) return true;
      int pid; GetWindowThreadProcessId(h, out pid);
      RECT r; GetWindowRect(h, out r);
      string pname = "";
      try { pname = System.Diagnostics.Process.GetProcessById(pid).ProcessName; } catch {}
      res.Add(String.Format("{0}|{1}|{2}|{3},{4},{5},{6}|{7}", h.ToString(), pid, pname, r.Left, r.Top, r.Right, r.Bottom, t));
      return true;
    }, IntPtr.Zero);
    res.Insert(0, "FG|" + fg.ToString());
    return res;
  }
}
"@
if (-not ("W" -as [type])) { Add-Type -TypeDefinition $code }
[W]::List() | ForEach-Object { Write-Output $_ }
