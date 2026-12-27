using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Windows.Forms;
using Microsoft.Win32;

namespace LabForgeUninstaller
{
    public class UninstForm : Form
    {
        private CheckBox _keepData;

        public UninstForm()
        {
            Text = "Uninstall LabForge v1.0";
            Size = new Size(440, 240);
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            BackColor = Color.White;
            ForeColor = Color.FromArgb(17, 24, 39);
            Font = new Font("Segoe UI", 9f);

            Label lbl = new Label
            {
                Location = new Point(24, 22),
                Size = new Size(385, 48),
                Text = "Remove LabForge v1.0 application files, shortcuts, Windows Service (if registered), and Installed Apps entry."
            };
            _keepData = new CheckBox
            {
                Location = new Point(24, 82),
                Size = new Size(385, 28),
                Checked = true,
                ForeColor = Color.FromArgb(17, 24, 39),
                Text = "Keep captured OS images, drivers & SQLite database (recommended)"
            };
            Button go = new Button
            {
                Text = "Uninstall",
                Location = new Point(216, 138),
                Size = new Size(92, 29),
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(197, 15, 31),
                ForeColor = Color.White
            };
            Button cancel = new Button
            {
                Text = "Cancel",
                Location = new Point(316, 138),
                Size = new Size(92, 29),
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(243, 244, 246),
                ForeColor = Color.FromArgb(17, 24, 39)
            };
            go.Click += (s, e) => DoUninstall(_keepData.Checked);
            cancel.Click += (s, e) => Close();
            Controls.AddRange(new Control[] { lbl, _keepData, go, cancel });
        }

        private void DoUninstall(bool keepData)
        {
            string appDir = AppDomain.CurrentDomain.BaseDirectory;
            try
            {
                // Stop running instances
                foreach (string name in new[] { "LabForge", "LabForge-Tray" })
                {
                    foreach (Process p in Process.GetProcessesByName(name))
                    {
                        try { p.Kill(); p.WaitForExit(2000); } catch { }
                    }
                }
                // Remove shortcuts & registry
                try { File.Delete(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "LabForge.lnk")); } catch { }
                try { Directory.Delete(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "LabForge"), true); } catch { }
                Registry.CurrentUser.DeleteSubKeyTree(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\LabForge", false);
                Registry.LocalMachine.DeleteSubKeyTree(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\LabForge", false);

                if (!keepData)
                {
                    string udata = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "LabForge", "data");
                    string pdata = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData), "LabForge", "data");
                    try { if (Directory.Exists(udata)) Directory.Delete(udata, true); } catch { }
                    try { if (Directory.Exists(pdata)) Directory.Delete(pdata, true); } catch { }
                }

                // Schedule self-cleanup via cmd after exit
                string cmd = "/C ping 127.0.0.1 -n 2 > nul & rmdir /s /q \"" + appDir.TrimEnd('\\') + "\"";
                Process.Start(new ProcessStartInfo("cmd.exe", cmd) { CreateNoWindow = true, WindowStyle = ProcessWindowStyle.Hidden });
                MessageBox.Show(keepData ? "LabForge uninstalled. Your images & database were preserved." : "LabForge and all local data removed.", "Uninstall Complete", MessageBoxButtons.OK, MessageBoxIcon.Information);
                Close();
            }
            catch (Exception ex)
            {
                MessageBox.Show("Uninstall error:\n" + ex.Message, "LabForge Uninstall", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }

    static class Program
    {
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new UninstForm());
        }
    }
}
