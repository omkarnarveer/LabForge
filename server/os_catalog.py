"""Automatic OS family & deployment profile detection across Windows, Linux, and macOS."""
from typing import Tuple


def detect_os_from_filename(filename: str) -> Tuple[str, str, str]:
    """Return (os_family, distro_profile, suggested_mode) from a real ISO / image filename."""
    fn = (filename or "").lower()

    if any(k in fn for k in ("win11", "win10", "windows", "en-us_win", "win_11", "win_10", "server_2022", "server_2025", "install.wim", "install.esd")):
        return ("WINDOWS", "win-autounattend", "FRESH_INSTALL" if fn.endswith((".iso", ".wim", ".esd")) else "CLONE")

    if any(k in fn for k in ("macos", "sonoma", "sequoia", "ventura", "monterey", "tahoe", "restore", ".ipsw", ".dmg")):
        return ("MACOS", "macos-mdm-asr", "FRESH_INSTALL" if fn.endswith(".ipsw") else "CLONE")

    if "ubuntu" in fn:
        return ("LINUX", "ubuntu-autoinstall", "FRESH_INSTALL" if fn.endswith(".iso") else "CLONE")

    if any(k in fn for k in ("debian", "kali", "mint", "pop-os", "zorin")):
        return ("LINUX", "debian-preseed", "FRESH_INSTALL" if fn.endswith(".iso") else "CLONE")

    if any(k in fn for k in ("fedora", "centos", "rocky", "alma", "rhel", "oracle")):
        return ("LINUX", "rhel-kickstart", "FRESH_INSTALL" if fn.endswith(".iso") else "CLONE")

    if any(k in fn for k in ("arch", "manjaro", "endeavour")):
        return ("LINUX", "arch-script", "FRESH_INSTALL" if fn.endswith(".iso") else "CLONE")

    if any(k in fn for k in ("dual", "win-linux", "win_linux")):
        return ("DUAL_WIN_LINUX", "dual-boot-gpt", "DUAL_BOOT")

    if fn.endswith((".zst", ".img", ".vhdx", ".vhd", ".raw")):
        return ("WINDOWS", "disk-clone", "CLONE")

    return ("LINUX", "generic-linux", "FRESH_INSTALL")
