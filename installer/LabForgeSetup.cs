using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("LabForge Setup")]
[assembly: AssemblyDescription("LabForge Computer Lab OS Deployment Suite Setup Installer")]
[assembly: AssemblyCompany("LabForge")]
[assembly: AssemblyProduct("LabForge")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

namespace LabForgeSetup
{
    public class InstallerCore
    {
        public string InstallDir;
        public bool CreateDesktop = true;
        public bool CreateStartMenu = true;
        public bool ApplyFirewall = false;
        public bool PerMachine = false;
        public bool RegisterService = false;

        public void Execute(Action<string, int> log)
        {
            log("Preparing directory: " + InstallDir, 10);
            Directory.CreateDirectory(InstallDir);

            string tmpZip = Path.Combine(Path.GetTempPath(), "lf_pay_" + Guid.NewGuid().ToString("N") + ".zip");
            log("Extracting embedded payload...", 26);
            using (Stream res = Assembly.GetExecutingAssembly().GetManifestResourceStream("LabForge-Payload.zip"))
            {
                if (res == null) throw new Exception("Embedded payload missing.");
                using (FileStream fs = File.Create(tmpZip)) res.CopyTo(fs);
            }
            using (ZipArchive za = ZipFile.OpenRead(tmpZip))
            {
                foreach (ZipArchiveEntry e in za.Entries)
                {
                    string dest = Path.Combine(InstallDir, e.FullName);
                    string dir = Path.GetDirectoryName(dest);
                    if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
                    if (!string.IsNullOrEmpty(e.Name)) e.ExtractToFile(dest, true);
                }
            }
            try { File.Delete(tmpZip); } catch { }

            log("Writing edition marker...", 58);
            File.WriteAllText(Path.Combine(InstallDir, "installed.flag"), "1.0.0\n");
            if (PerMachine) File.WriteAllText(Path.Combine(InstallDir, "system.flag"), "1.0.0\n");

            string exePath = Path.Combine(InstallDir, "LabForge.exe");
            string trayPath = Path.Combine(InstallDir, "LabForge-Tray.exe");
            string icoPath = Path.Combine(InstallDir, "labforge.ico");
            string uninstPath = Path.Combine(InstallDir, "Uninstall.exe");

            if (CreateDesktop)
            {
                log("Creating Desktop shortcut...", 68);
                CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "LabForge.lnk"), exePath, PerMachine ? "--system" : "--installed", InstallDir, icoPath);
            }
            if (CreateStartMenu)
            {
                log("Creating Start Menu shortcuts...", 76);
                string sm = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "LabForge");
                Directory.CreateDirectory(sm);
                CreateShortcut(Path.Combine(sm, "LabForge.lnk"), exePath, PerMachine ? "--system" : "--installed", InstallDir, icoPath);
                if (File.Exists(trayPath)) CreateShortcut(Path.Combine(sm, "LabForge System Tray.lnk"), trayPath, "", InstallDir, icoPath);
                if (File.Exists(uninstPath)) CreateShortcut(Path.Combine(sm, "Uninstall LabForge.lnk"), uninstPath, "", InstallDir, icoPath);
            }

            log("Registering Add/Remove Programs...", 86);
            RegistryKey root = PerMachine ? Registry.LocalMachine : Registry.CurrentUser;
            using (RegistryKey key = root.CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\LabForge"))
            {
                key.SetValue("DisplayName", "LabForge — Lab OS Deployment Suite");
                key.SetValue("DisplayVersion", "1.0.0");
                key.SetValue("Publisher", "LabForge");
                key.SetValue("InstallLocation", InstallDir);
                key.SetValue("DisplayIcon", icoPath);
                key.SetValue("UninstallString", "\"" + uninstPath + "\"");
                key.SetValue("NoModify", 1, RegistryValueKind.DWord);
                key.SetValue("NoRepair", 1, RegistryValueKind.DWord);
            }

            if (ApplyFirewall)
            {
                string fw = Path.Combine(InstallDir, "labforge-firewall.ps1");
                if (File.Exists(fw))
                {
                    log("Applying scoped Private/Domain firewall rules...", 93);
                    try
                    {
                        Process.Start(new ProcessStartInfo("powershell.exe", "-NoProfile -ExecutionPolicy Bypass -File \"" + fw + "\"") { Verb = "runas", UseShellExecute = true });
                    }
                    catch { log("Firewall elevation skipped.", 94); }
                }
            }

            if (RegisterService)
            {
                log("Registering headless auto-start task (LabForgeServer)...", 97);
                try
                {
                    Process.Start(new ProcessStartInfo("schtasks.exe", "/Create /F /SC ONLOGON /TN LabForgeServer /TR \"\\\"" + exePath + "\\\" --service\"") { CreateNoWindow = true, WindowStyle = ProcessWindowStyle.Hidden });
                }
                catch { }
            }

            log("Installation complete!", 100);
        }

        private void CreateShortcut(string path, string target, string args, string wd, string icon)
        {
            Type t = Type.GetTypeFromProgID("WScript.Shell");
            dynamic sh = Activator.CreateInstance(t);
            dynamic sc = sh.CreateShortcut(path);
            sc.TargetPath = target; sc.Arguments = args; sc.WorkingDirectory = wd;
            if (File.Exists(icon)) sc.IconLocation = icon;
            sc.Save();
        }
    }

    public class SetupForm : Form
    {
        private int _step = 0;
        private Panel _body;
        private Label _title, _sub;
        private Button _back, _next, _cancel;
        private TextBox _pathBox, _logBox;
        private CheckBox _chkDesk, _chkSm, _chkFw, _chkSys, _chkSvc, _chkLaunch;
        private ProgressBar _bar;
        private InstallerCore _core = new InstallerCore();

        public SetupForm()
        {
            _core.InstallDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "LabForge");
            Text = "LabForge v1.0 Setup — Supports Silent /S";
            Size = new Size(590, 470);
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen;
            BackColor = Color.FromArgb(245, 246, 248); ForeColor = Color.FromArgb(17, 24, 39);
            Font = new Font("Segoe UI", 9f);
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

            Panel head = new Panel { Dock = DockStyle.Top, Height = 76, BackColor = Color.White };
            head.Controls.Add(new Panel { Dock = DockStyle.Bottom, Height = 1, BackColor = Color.FromArgb(197, 203, 212) });
            PictureBox pb = new PictureBox { Size = new Size(44, 44), Location = new Point(18, 16), SizeMode = PictureBoxSizeMode.Zoom };
            using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("labforge-64.png")) { if (s != null) pb.Image = Image.FromStream(s); }
            _title = new Label { Location = new Point(74, 15), Size = new Size(480, 24), Font = new Font("Segoe UI", 12f, FontStyle.Bold), ForeColor = Color.FromArgb(17, 24, 39) };
            _sub = new Label { Location = new Point(74, 41), Size = new Size(480, 20), Font = new Font("Segoe UI", 8.75f), ForeColor = Color.FromArgb(82, 93, 109) };
            head.Controls.AddRange(new Control[] { pb, _title, _sub });

            Panel foot = new Panel { Dock = DockStyle.Bottom, Height = 52, BackColor = Color.FromArgb(240, 242, 245) };
            foot.Controls.Add(new Panel { Dock = DockStyle.Top, Height = 1, BackColor = Color.FromArgb(197, 203, 212) });
            _back = Btn("< Back", 286, false); _next = Btn("Next >", 382, true); _cancel = Btn("Cancel", 478, false);
            _back.Click += (s, e) => { if (_step > 0) { _step--; Render(); } };
            _next.Click += OnNext; _cancel.Click += (s, e) => Close();
            foot.Controls.AddRange(new Control[] { _back, _next, _cancel });

            _body = new Panel { Dock = DockStyle.Fill, BackColor = Color.White };
            Controls.AddRange(new Control[] { _body, foot, head });
            Render();
        }

        private Button Btn(string t, int x, bool p)
        {
            Button b = new Button { Text = t, Location = new Point(x, 12), Size = new Size(86, 28), FlatStyle = FlatStyle.Flat, BackColor = p ? Color.FromArgb(0, 120, 212) : Color.FromArgb(243, 244, 246), ForeColor = p ? Color.White : Color.FromArgb(17, 24, 39) };
            b.FlatAppearance.BorderColor = p ? Color.FromArgb(0, 90, 158) : Color.FromArgb(181, 188, 199);
            return b;
        }
        private CheckBox Chk(string t, int y, bool c)
        {
            return new CheckBox { Text = t, Location = new Point(26, y), Size = new Size(520, 24), Checked = c, ForeColor = Color.FromArgb(17, 24, 39) };
        }

        private void Render()
        {
            _body.Controls.Clear();
            _back.Enabled = _step == 1; _cancel.Enabled = _step != 2;
            if (_step == 0)
            {
                _title.Text = "Welcome to LabForge v1.0 Setup";
                _sub.Text = "Production Computer Lab OS Deployment Suite";
                _next.Text = "Next";
                _body.Controls.Add(new Label { Location = new Point(26, 22), Size = new Size(520, 170), ForeColor = Color.FromArgb(31, 41, 55), Text = "Includes:\n  •  LabForge Control Plane (SQLite WAL + PostgreSQL 16 ready)\n  •  Native System Tray Launcher (LabForge-Tray.exe)\n  •  RFC 2131 ProxyDHCP, RFC 2347 TFTP & LFMC Multicast Engines\n  •  GUI Uninstaller preserving OS images & database\n\nSilent Enterprise Rollout:\n  LabForge-Setup-v1.0-win-x64.exe /S /D=C:\\LabForge" });
            }
            else if (_step == 1)
            {
                _title.Text = "Destination & Components"; _sub.Text = "Configure shortcuts, storage path & firewall"; _next.Text = "Install";
                _pathBox = new TextBox { Text = _core.InstallDir, Location = new Point(26, 38), Size = new Size(422, 25), BackColor = Color.White, ForeColor = Color.FromArgb(17, 24, 39), BorderStyle = BorderStyle.FixedSingle };
                Button br = Btn("Browse", 458, false); br.Location = new Point(458, 36);
                br.Click += (s, e) => { using (FolderBrowserDialog f = new FolderBrowserDialog()) { if (f.ShowDialog() == DialogResult.OK) _pathBox.Text = Path.Combine(f.SelectedPath, "LabForge"); } };
                _chkDesk = Chk("Create Desktop shortcut", 82, true);
                _chkSm = Chk("Create Start Menu & System Tray shortcuts", 110, true);
                _chkSys = Chk("Store images & DB in %ProgramData%\\LabForge (Server / Multi-user)", 138, false);
                _chkFw = Chk("Apply scoped Windows Firewall rules (requests UAC once)", 166, false);
                _chkSvc = Chk("Register headless auto-start task (LabForgeServer)", 194, false);
                _body.Controls.AddRange(new Control[] { new Label { Text = "Install Folder:", Location = new Point(26, 16), Size = new Size(160, 20) }, _pathBox, br, _chkDesk, _chkSm, _chkSys, _chkFw, _chkSvc });
            }
            else if (_step == 2)
            {
                _title.Text = "Installing LabForge..."; _sub.Text = "Please wait while files are extracted"; _next.Enabled = false;
                _bar = new ProgressBar { Location = new Point(26, 26), Size = new Size(518, 22), Maximum = 100 };
                _logBox = new TextBox { Location = new Point(26, 62), Size = new Size(518, 178), Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, BackColor = Color.FromArgb(247, 249, 252), ForeColor = Color.FromArgb(17, 24, 39), Font = new Font("Consolas", 8.5f), BorderStyle = BorderStyle.FixedSingle };
                _body.Controls.AddRange(new Control[] { _bar, _logBox });
                Task.Run(() =>
                {
                    try { _core.Execute((m, p) => Invoke((Action)(() => { _logBox.AppendText(m + "\r\n"); _bar.Value = p; }))); Invoke((Action)(() => { _step = 3; Render(); })); }
                    catch (Exception ex) { Invoke((Action)(() => { MessageBox.Show(ex.Message, "Install Failed"); _cancel.Enabled = true; })); }
                });
            }
            else
            {
                _title.Text = "Setup Complete"; _sub.Text = "LabForge v1.0 is ready"; _next.Text = "Finish"; _next.Enabled = true; _cancel.Visible = false;
                _body.Controls.Add(new Label { Location = new Point(26, 28), Size = new Size(520, 62), Text = "Installed cleanly to:\n" + _core.InstallDir });
                _chkLaunch = Chk("Launch LabForge Dashboard now", 104, true);
                _body.Controls.Add(_chkLaunch);
            }
        }

        private void OnNext(object sender, EventArgs e)
        {
            if (_step == 1)
            {
                _core.InstallDir = _pathBox.Text.Trim();
                _core.CreateDesktop = _chkDesk.Checked; _core.CreateStartMenu = _chkSm.Checked;
                _core.PerMachine = _chkSys.Checked; _core.ApplyFirewall = _chkFw.Checked; _core.RegisterService = _chkSvc.Checked;
                _step = 2; Render();
            }
            else if (_step == 3)
            {
                if (_chkLaunch != null && _chkLaunch.Checked)
                    Process.Start(new ProcessStartInfo(Path.Combine(_core.InstallDir, "LabForge.exe"), _core.PerMachine ? "--system" : "--installed") { WorkingDirectory = _core.InstallDir });
                Close();
            }
            else { _step++; Render(); }
        }
    }

    static class Program
    {
        [STAThread]
        static void Main(string[] args)
        {
            bool silent = false;
            string customDir = null;
            bool system = false;
            foreach (string a in args)
            {
                if (a.Equals("/S", StringComparison.OrdinalIgnoreCase) || a.Equals("--silent", StringComparison.OrdinalIgnoreCase)) silent = true;
                else if (a.StartsWith("/D=", StringComparison.OrdinalIgnoreCase)) customDir = a.Substring(3).Trim('"');
                else if (a.Equals("/SYSTEM", StringComparison.OrdinalIgnoreCase)) system = true;
            }
            if (silent)
            {
                InstallerCore core = new InstallerCore
                {
                    InstallDir = customDir ?? Path.Combine(system ? Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles) : Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "LabForge"),
                    PerMachine = system,
                    ApplyFirewall = system
                };
                core.Execute((m, p) => { });
                return;
            }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new SetupForm());
        }
    }
}
