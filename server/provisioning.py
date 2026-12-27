"""Per-PC Unattended OS Provisioning Generators (Windows Autounattend.xml, SetupComplete, Linux Autoinstall)."""
import base64
import html
import re
from typing import Dict, List


def expand_hostname(pattern: str, index: int) -> str:
    """Expand hostname template like 'LAB-A-{01}', 'CS-{001}', 'PC-{00}', or 'LAB-{n}'."""
    pat = (pattern or "LAB-PC-{01}").strip()
    m = re.search(r"\{(0+1?|1)\}", pat)
    if m:
        width = len(m.group(1))
        val = str(index).zfill(width)
        return pat[: m.start()] + val + pat[m.end() :]
    if "{n}" in pat:
        return pat.replace("{n}", str(index))
    return f"{pat}-{index:02d}"


def _xml_esc(s: str) -> str:
    return html.escape(str(s or ""), quote=True)


def render_windows_autounattend(cfg: dict, hostname: str, server_url: str, mac: str) -> str:
    """Generate production UEFI/GPT Windows 10/11 Autounattend.xml for a single target PC."""
    username = _xml_esc(cfg.get("username") or "LabAdmin")
    password = cfg.get("password") or ""
    pw_xml = _xml_esc(password)
    pw_b64 = base64.b64encode((password + "Password").encode("utf-16-le")).decode("ascii")
    tz = _xml_esc(cfg.get("timezone") or "India Standard Time")
    locale = _xml_esc(cfg.get("locale") or "en-US")
    product_key = _xml_esc(cfg.get("windowsProductKey") or "")
    auto_logon = "true" if cfg.get("autoLogon", False) else "false"
    wipe_mode = cfg.get("partitionLayout") or "single_os"  # single_os | os_plus_data | dual_boot
    data_gb = max(10, int(cfg.get("dataPartGb") or 100))

    if wipe_mode == "os_plus_data":
        # Reserve EFI (512MB) + MSR (16MB) + OS (remaining) + Data D: (fixed GB)
        create_parts = f"""
        <CreatePartitions>
          <CreatePartition wcm:action="add"><Order>1</Order><Type>EFI</Type><Size>512</Size></CreatePartition>
          <CreatePartition wcm:action="add"><Order>2</Order><Type>MSR</Type><Size>16</Size></CreatePartition>
          <CreatePartition wcm:action="add"><Order>3</Order><Type>Primary</Type><Extend>true</Extend></CreatePartition>
          <CreatePartition wcm:action="add"><Order>4</Order><Type>Primary</Type><Size>{data_gb * 1024}</Size></CreatePartition>
        </CreatePartitions>
        <ModifyPartitions>
          <ModifyPartition wcm:action="add"><Order>1</Order><PartitionID>1</PartitionID><Format>FAT32</Format><Label>System</Label></ModifyPartition>
          <ModifyPartition wcm:action="add"><Order>2</Order><PartitionID>3</PartitionID><Format>NTFS</Format><Label>Windows</Label><Letter>C</Letter></ModifyPartition>
          <ModifyPartition wcm:action="add"><Order>3</Order><PartitionID>4</PartitionID><Format>NTFS</Format><Label>LabData</Label><Letter>D</Letter></ModifyPartition>
        </ModifyPartitions>"""
    else:
        create_parts = """
        <CreatePartitions>
          <CreatePartition wcm:action="add"><Order>1</Order><Type>EFI</Type><Size>512</Size></CreatePartition>
          <CreatePartition wcm:action="add"><Order>2</Order><Type>MSR</Type><Size>16</Size></CreatePartition>
          <CreatePartition wcm:action="add"><Order>3</Order><Type>Primary</Type><Extend>true</Extend></CreatePartition>
        </CreatePartitions>
        <ModifyPartitions>
          <ModifyPartition wcm:action="add"><Order>1</Order><PartitionID>1</PartitionID><Format>FAT32</Format><Label>System</Label></ModifyPartition>
          <ModifyPartition wcm:action="add"><Order>2</Order><PartitionID>3</PartitionID><Format>NTFS</Format><Label>Windows</Label><Letter>C</Letter></ModifyPartition>
        </ModifyPartitions>"""

    key_block = (
        f"<ProductKey><Key>{product_key}</Key><WillShowUI>OnError</WillShowUI></ProductKey>"
        if product_key
        else "<ProductKey><WillShowUI>OnError</WillShowUI></ProductKey>"
    )

    domain = _xml_esc(cfg.get("domainName") or "")
    domain_user = _xml_esc(cfg.get("domainUser") or "")
    domain_block = ""
    if domain and domain_user:
        domain_block = f"""
    <component name="Microsoft-Windows-UnattendedJoin" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
      <Identification>
        <JoinDomain>{domain}</JoinDomain>
        <Credentials><Domain>{domain}</Domain><Username>{domain_user}</Username></Credentials>
      </Identification>
    </component>"""

    post_url = f"{server_url.rstrip('/')}/api/answers/{_xml_esc(cfg.get('jobId', 'active'))}/{_xml_esc(mac)}/postinstall.ps1"

    return f"""<?xml version="1.0" encoding="utf-8"?>
<unattend xmlns="urn:schemas-microsoft-com:unattend" xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
  <!-- Generated dynamically by LabForge for {_xml_esc(hostname)} ({_xml_esc(mac)}) -->
  <settings pass="windowsPE">
    <component name="Microsoft-Windows-International-Core-WinPE" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
      <SetupUILanguage><UILanguage>{locale}</UILanguage></SetupUILanguage>
      <InputLocale>{locale}</InputLocale><SystemLocale>{locale}</SystemLocale><UILanguage>{locale}</UILanguage><UserLocale>{locale}</UserLocale>
    </component>
    <component name="Microsoft-Windows-Setup" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
      <DiskConfiguration>
        <Disk wcm:action="add">
          <DiskID>0</DiskID>
          <WillWipeDisk>true</WillWipeDisk>
          {create_parts}
        </Disk>
      </DiskConfiguration>
      <ImageInstall>
        <OSImage>
          <InstallTo><DiskID>0</DiskID><PartitionID>3</PartitionID></InstallTo>
          <InstallToAvailablePartition>false</InstallToAvailablePartition>
        </OSImage>
      </ImageInstall>
      <UserData>
        <AcceptEula>true</AcceptEula>
        <Organization>{_xml_esc(cfg.get('organization') or 'LabForge Managed Lab')}</Organization>
        {key_block}
      </UserData>
    </component>
  </settings>
  <settings pass="specialize">
    <component name="Microsoft-Windows-Shell-Setup" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
      <ComputerName>{_xml_esc(hostname)}</ComputerName>
      <TimeZone>{tz}</TimeZone>
    </component>{domain_block}
  </settings>
  <settings pass="oobeSystem">
    <component name="Microsoft-Windows-Shell-Setup" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
      <OOBE>
        <HideEULAPage>true</HideEULAPage>
        <HideOEMRegistrationScreen>true</HideOEMRegistrationScreen>
        <HideOnlineAccountScreens>true</HideOnlineAccountScreens>
        <HideWirelessSetupInOOBE>true</HideWirelessSetupInOOBE>
        <ProtectYourPC>3</ProtectYourPC>
      </OOBE>
      <UserAccounts>
        <LocalAccounts>
          <LocalAccount wcm:action="add">
            <Name>{username}</Name>
            <Group>Administrators</Group>
            <Password><Value>{pw_xml}</Value><PlainText>true</PlainText></Password>
          </LocalAccount>
        </LocalAccounts>
      </UserAccounts>
      <AutoLogon>
        <Enabled>{auto_logon}</Enabled>
        <LogonCount>1</LogonCount>
        <Username>{username}</Username>
        <Password><Value>{pw_b64}</Value><PlainText>false</PlainText></Password>
      </AutoLogon>
      <FirstLogonCommands>
        <SynchronousCommand wcm:action="add">
          <Order>1</Order>
          <Description>LabForge Post-Install Provisioning, Activation &amp; Telemetry</Description>
          <CommandLine>powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Invoke-WebRequest -Uri '{post_url}' -OutFile C:\\LabForge_post.ps1 -UseBasicParsing; &amp; C:\\LabForge_post.ps1"</CommandLine>
        </SynchronousCommand>
      </FirstLogonCommands>
    </component>
  </settings>
</unattend>
"""


def render_windows_postinstall_ps1(cfg: dict, hostname: str, server_url: str, mac: str, packages: List[Dict]) -> str:
    """First-boot script: legitimate licensed activation (MAK / org KMS), silent software installs & telemetry."""
    lines = [
        "# LabForge Automated Post-Install Script (First Boot)",
        f"# Target: {hostname} ({mac})",
        "$ErrorActionPreference = 'Continue'",
        f"$Server = '{server_url.rstrip('/')}'",
        f"$Mac = '{mac}'",
        "function Report($phase, $pct, $msg, $lvl='INFO') {",
        "  $body = @{ mac=$Mac; phase=$phase; progressPct=$pct; speedMbps=0; log=$msg; level=$lvl } | ConvertTo-Json -Compress",
        "  try { Invoke-RestMethod -Uri \"$Server/api/agent/telemetry\" -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 5 | Out-Null } catch {}",
        "}",
        "Report 'INJECTING_DRIVERS' 90 'Running Windows post-install provisioning...'",
        "New-Item -ItemType Directory -Force 'C:\\LabForge\\tmp' | Out-Null",
    ]

    # Licensed Windows activation (MAK/Retail key OR organization's legitimate KMS server)
    win_key = (cfg.get("windowsProductKey") or "").strip()
    kms_host = (cfg.get("kmsServer") or "").strip()
    if kms_host:
        lines += [
            f"Report 'UEFI_REPAIR' 93 'Activating Windows via org KMS ({kms_host})...'",
            f"cscript //nologo C:\\Windows\\System32\\slmgr.vbs /skms {kms_host}",
            "cscript //nologo C:\\Windows\\System32\\slmgr.vbs /ato",
        ]
    elif win_key:
        lines += [
            "Report 'UEFI_REPAIR' 93 'Applying licensed Windows product key...'",
            f"cscript //nologo C:\\Windows\\System32\\slmgr.vbs /ipk {win_key}",
            "cscript //nologo C:\\Windows\\System32\\slmgr.vbs /ato",
        ]
    elif cfg.get("activateOem", False):
        lines += [
            "Report 'UEFI_REPAIR' 93 'Activating Windows using motherboard OEM MSDM license...'",
            "cscript //nologo C:\\Windows\\System32\\slmgr.vbs /ato",
        ]

    # Licensed Office Volume/KMS activation
    office_key = (cfg.get("officeProductKey") or "").strip()
    if cfg.get("activateOffice", False) or office_key or kms_host:
        lines += [
            "$ospp = Get-ChildItem 'C:\\Program Files\\Microsoft Office\\*\\OSPP.VBS','C:\\Program Files (x86)\\Microsoft Office\\*\\OSPP.VBS' -ErrorAction SilentlyContinue | Select-Object -First 1",
            "if ($ospp) {",
        ]
        if kms_host:
            lines.append(f"  cscript //nologo $ospp.FullName /sethst:{kms_host}")
        if office_key:
            lines.append(f"  cscript //nologo $ospp.FullName /inpkey:{office_key}")
        lines += [
            "  cscript //nologo $ospp.FullName /act",
            "  Report 'UEFI_REPAIR' 95 'Office licensed activation executed.'",
            "}",
        ]

    # Silent software packages hosted on Master PC
    for idx, pkg in enumerate(packages, 1):
        fname = pkg.get("filename", "")
        silent = pkg.get("silentArgs") or "/S"
        pct = min(98, 94 + idx)
        if not fname:
            continue
        lines += [
            f"Report 'VERIFYING' {pct} 'Installing {pkg.get('name', fname)}...'",
            f"$dl = 'C:\\LabForge\\tmp\\{fname}'",
            f"Invoke-WebRequest -Uri \"$Server/software/{fname}\" -OutFile $dl -UseBasicParsing",
            "if ($dl -like '*.msi') { Start-Process msiexec.exe -ArgumentList \"/i `\"$dl`\" /qn /norestart\" -Wait }",
            f"else {{ Start-Process $dl -ArgumentList '{silent}' -Wait }}",
        ]

    lines += [
        "Remove-Item -Recurse -Force 'C:\\LabForge\\tmp' -ErrorAction SilentlyContinue",
        "Report 'COMPLETED' 100 'OS setup, activation & software complete!' 'OK'",
    ]
    return "\r\n".join(lines) + "\r\n"


def render_linux_autoinstall(cfg: dict, hostname: str, server_url: str, mac: str) -> str:
    """Generate Ubuntu 22.04/24.04 Autoinstall cloud-config YAML."""
    user = cfg.get("username") or "labadmin"
    tz = cfg.get("timezone") or "UTC"
    extra_pkgs = cfg.get("linuxPackages") or "build-essential git curl vim"
    pkg_lines = "\n".join(f"    - {p}" for p in extra_pkgs.split() if p.strip())
    return (
        "#cloud-config\n"
        f"# Generated dynamically by LabForge for {hostname} ({mac})\n"
        "autoinstall:\n"
        "  version: 1\n"
        f"  locale: {cfg.get('locale') or 'en_US.UTF-8'}\n"
        f"  timezone: {tz}\n"
        "  identity:\n"
        f"    hostname: {hostname}\n"
        f"    username: {user}\n"
        "  storage:\n"
        "    layout:\n"
        "      name: direct\n"
        "  packages:\n"
        f"{pkg_lines}\n"
        "  late-commands:\n"
        f"    - curl -sS -X POST -H 'Content-Type: application/json' -d '{{\"mac\":\"{mac}\",\"phase\":\"COMPLETED\",\"progressPct\":100,\"log\":\"Ubuntu autoinstall finished\"}}' {server_url.rstrip('/')}/api/agent/telemetry || true\n"
    )


def render_debian_preseed(cfg: dict, hostname: str, server_url: str, mac: str) -> str:
    """Generate Debian / Kali / Mint unattended preseed.cfg."""
    user = cfg.get("username") or "labadmin"
    tz = cfg.get("timezone") or "UTC"
    pkgs = cfg.get("linuxPackages") or "openssh-server git curl vim"
    return (
        f"# LabForge Debian Preseed for {hostname} ({mac})\n"
        f"d-i debian-installer/locale string {cfg.get('locale') or 'en_US.UTF-8'}\n"
        f"d-i netcfg/get_hostname string {hostname}\n"
        f"d-i time/zone string {tz}\n"
        f"d-i passwd/user-fullname string {user}\n"
        f"d-i passwd/username string {user}\n"
        "d-i partman-auto/method string regular\n"
        "d-i partman-auto/choose_recipe select atomic\n"
        "d-i partman/confirm_write_new_label boolean true\n"
        f"d-i pkgsel/include string {pkgs}\n"
        f"d-i preseed/late_command string in-target curl -sS -X POST -H 'Content-Type: application/json' -d '{{\"mac\":\"{mac}\",\"phase\":\"COMPLETED\",\"progressPct\":100}}' {server_url.rstrip('/')}/api/agent/telemetry || true\n"
    )


def render_fedora_kickstart(cfg: dict, hostname: str, server_url: str, mac: str) -> str:
    """Generate Fedora / RHEL / Rocky / AlmaLinux Kickstart (ks.cfg)."""
    user = cfg.get("username") or "labadmin"
    tz = cfg.get("timezone") or "UTC"
    return (
        f"# LabForge Kickstart for {hostname} ({mac})\n"
        f"lang {cfg.get('locale') or 'en_US.UTF-8'}\n"
        f"timezone {tz} --utc\n"
        f"network --bootproto=dhcp --hostname={hostname}\n"
        f"user --name={user} --groups=wheel\n"
        "zerombr\nclearpart --all --initlabel\nautopart --type=plain\n"
        "%packages\n@core\ngit\ncurl\nvim\n%end\n"
        f"%post\ncurl -sS -X POST -H 'Content-Type: application/json' -d '{{\"mac\":\"{mac}\",\"phase\":\"COMPLETED\",\"progressPct\":100}}' {server_url.rstrip('/')}/api/agent/telemetry || true\n%end\n"
    )


def render_macos_setup_sh(cfg: dict, hostname: str, server_url: str, mac: str) -> str:
    """Generate macOS post-enrollment / Recovery automation script (Intel & Apple Silicon)."""
    user = cfg.get("username") or "labadmin"
    return (
        "#!/usr/bin/env bash\n"
        f"# LabForge macOS Provisioning Script for {hostname} ({mac})\n"
        "set -euo pipefail\n"
        f"SERVER='{server_url.rstrip('/')}'\n"
        f"HOST='{hostname}'\n"
        f"scutil --set ComputerName \"$HOST\"\n"
        f"scutil --set LocalHostName \"$HOST\"\n"
        f"scutil --set HostName \"$HOST\"\n"
        "# Enable SSH & Remote Management for Lab IT (skip if MDM already manages)\n"
        "systemsetup -setremotelogin on || true\n"
        f"echo 'Configured macOS host $HOST for user {user}'\n"
        f"curl -sS -X POST -H 'Content-Type: application/json' -d '{{\"mac\":\"{mac}\",\"phase\":\"COMPLETED\",\"progressPct\":100,\"log\":\"macOS provisioning complete\"}}' \"$SERVER/api/agent/telemetry\" || true\n"
    )


def render_macos_mobileconfig(cfg: dict, hostname: str, server_url: str, mac: str) -> str:
    """Generate Apple .mobileconfig enrollment profile metadata (works on Intel & Apple Silicon Macs)."""
    org = _xml_esc(cfg.get("organization") or "LabForge Managed Mac Lab")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0"><dict>\n'
        f'  <key>PayloadDisplayName</key><string>LabForge Lab Enrollment ({_xml_esc(hostname)})</string>\n'
        '  <key>PayloadIdentifier</key><string>com.labforge.macos.enrollment</string>\n'
        f'  <key>PayloadOrganization</key><string>{org}</string>\n'
        '  <key>PayloadType</key><string>Configuration</string>\n'
        '  <key>PayloadUUID</key><string>8F4C7F1A-6B0D-4A21-A42D-4948D001C100</string>\n'
        '  <key>PayloadVersion</key><integer>1</integer>\n'
        '  <key>PayloadDescription</key><string>Run post-enrollment script from '
        f'{_xml_esc(server_url.rstrip("/"))}/api/answers/active/{_xml_esc(mac)}/macos-setup.sh via MDM (Apple School/Business Manager or Apple Configurator 2 for M-series Macs).</string>\n'
        '</dict></plist>\n'
    )

