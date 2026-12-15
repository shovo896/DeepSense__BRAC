param(
    [string]$Action = "focus",
    [string]$Match = "msedge",
    [int]$X = 0,
    [int]$Y = 0,
    [string]$Out = "E:\DeepsenseBracu\DeepSense__BRAC\_ui_shot.png",
    [int]$WaitMs = 700
)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$code = @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class U {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out int pid);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(int a, int b, bool attach);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, IntPtr e);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }

  public static IntPtr Find(string match) {
    IntPtr found = IntPtr.Zero;
    EnumWindows((h, l) => {
      if (!IsWindowVisible(h)) return true;
      var sb = new StringBuilder(512);
      GetWindowTextW(h, sb, 512);
      string t = sb.ToString();
      if (t.Length == 0) return true;
      int pid; GetWindowThreadProcessId(h, out pid);
      string pname = "";
      try { pname = System.Diagnostics.Process.GetProcessById(pid).ProcessName; } catch {}
      if (pname.Equals(match, StringComparison.OrdinalIgnoreCase) && found == IntPtr.Zero) { found = h; }
      return true;
    }, IntPtr.Zero);
    return found;
  }
  public static void ForceForeground(IntPtr target) {
    IntPtr fg = GetForegroundWindow();
    int pidTmp = 0;
    int a = GetWindowThreadProcessId(fg, out pidTmp);
    int b = GetWindowThreadProcessId(target, out pidTmp);
    ShowWindow(target, 9);
    BringWindowToTop(target);
    AttachThreadInput(a, b, true);
    SetForegroundWindow(target);
    AttachThreadInput(a, b, false);
  }
  public static void Click(int x, int y) {
    SetCursorPos(x, y);
    System.Threading.Thread.Sleep(120);
    mouse_event(0x0002, 0, 0, 0, IntPtr.Zero);
    System.Threading.Thread.Sleep(60);
    mouse_event(0x0004, 0, 0, 0, IntPtr.Zero);
  }
}
"@
if (-not ("U" -as [type])) { Add-Type -TypeDefinition $code }
[U]::SetProcessDPIAware() | Out-Null

$h = [U]::Find($Match)
if ($h -eq [IntPtr]::Zero) { throw "window not found: $Match" }
$r = New-Object U+RECT
[U]::GetWindowRect($h, [ref]$r) | Out-Null

switch ($Action) {
    "focus" { [U]::ForceForeground($h); Start-Sleep -Milliseconds $WaitMs }
    "click" {
        [U]::ForceForeground($h); Start-Sleep -Milliseconds 300
        [U]::Click(($r.Left + $X), ($r.Top + $Y)); Start-Sleep -Milliseconds $WaitMs
    }
    "shot" {
        $w = $r.Right - $r.Left; $ht = $r.Bottom - $r.Top
        $bmp = New-Object System.Drawing.Bitmap($w, $ht)
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $hdc = $g.GetHdc()
        [U]::PrintWindow($h, $hdc, 2) | Out-Null
        $g.ReleaseHdc($hdc); $g.Dispose()
        $bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
    }
    "fullshot" {
        $b = [System.Windows.Forms.SystemInformation]::VirtualScreen
        $bmp = New-Object System.Drawing.Bitmap($b.Width, $b.Height)
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.CopyFromScreen($b.Left, $b.Top, 0, 0, $bmp.Size)
        $bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $bmp.Dispose()
    }
}
Write-Output ("hwnd={0} rect={1},{2},{3},{4}" -f $h, $r.Left, $r.Top, $r.Right, $r.Bottom)
