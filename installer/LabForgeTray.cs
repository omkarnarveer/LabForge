using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Windows.Forms;

namespace LabForgeTray
{
    static class Program
    {
        private static NotifyIcon _tray;
        private static Process _serverProc;
        private static string _appDir;

        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            _appDir = AppDomain.CurrentDomain.BaseDirectory;

            StartDaemonIfNeeded(false);

            ContextMenuStrip menu = new ContextMenuStrip();
            menu.Items.Add("Open LabForge Dashboard", null, (s, e) => OpenUrl("http://127.0.0.1:8080"));
            menu.Items.Add("Restart as Administrator (Bind PXE UDP 69/4011)", null, (s, e) => { StopDaemon(); StartDaemonIfNeeded(true); });
            menu.Items.Add("Open Data & Images Folder", null, (s, e) => OpenDataFolder());
            menu.Items.Add(new ToolStripSeparator());
            menu.Items.Add("Exit LabForge Tray", null, (s, e) => { StopDaemon(); _tray.Visible = false; Application.Exit(); });

            Icon ico = SystemIcons.Application;
            string icoPath = Path.Combine(_appDir, "labforge.ico");
            if (File.Exists(icoPath)) { try { ico = new Icon(icoPath); } catch { } }

            _tray = new NotifyIcon
            {
                Icon = ico,
                Text = "LabForge Control Plane — Running",
                ContextMenuStrip = menu,
                Visible = true
            };
            _tray.DoubleClick += (s, e) => OpenUrl("http://127.0.0.1:8080");
            _tray.ShowBalloonTip(2500, "LabForge Control Plane", "Running at http://127.0.0.1:8080", ToolTipIcon.Info);

            Application.Run();
        }

        private static string FindMainExe()
        {
            string a = Path.Combine(_appDir, "LabForge.exe");
            if (File.Exists(a)) return a;
            string b = Path.Combine(_appDir, "LabForge-Portable-v1.0-win-x64.exe");
            return File.Exists(b) ? b : null;
        }

        private static void StartDaemonIfNeeded(bool elevate)
        {
            string exe = FindMainExe();
            if (exe == null) return;
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo(exe, "--headless")
                {
                    WorkingDirectory = _appDir,
                    UseShellExecute = elevate,
                    CreateNoWindow = !elevate
                };
                if (elevate) psi.Verb = "runas";
                _serverProc = Process.Start(psi);
            }
            catch { }
        }

        private static void StopDaemon()
        {
            try { if (_serverProc != null && !_serverProc.HasExited) _serverProc.Kill(); } catch { }
        }

        private static void OpenUrl(string url)
        {
            try { Process.Start(new ProcessStartInfo(url) { UseShellExecute = true }); } catch { }
        }

        private static void OpenDataFolder()
        {
            string local = Path.Combine(_appDir, "data");
            if (!Directory.Exists(local))
                local = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData), "LabForge", "data");
            if (!Directory.Exists(local))
                local = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "LabForge", "data");
            Directory.CreateDirectory(local);
            try { Process.Start("explorer.exe", local); } catch { }
        }
    }
}
