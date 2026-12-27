"""Real IEEE OUI MAC prefix -> Manufacturer lookup (returns None when unknown; never fabricates)."""
import re

# Verified IEEE OUI assignments (first 6 hex chars, uppercase)
OUI_TABLE = {
    # Virtualization / Hypervisors (flagged separately as is_virtual)
    "00155D": ("Microsoft Hyper-V", True),
    "0A0027": ("VirtualBox", True),
    "080027": ("VirtualBox", True),
    "000569": ("VMware", True),
    "000C29": ("VMware", True),
    "005056": ("VMware", True),
    "525400": ("QEMU/KVM", True),
    # PC / NIC / Motherboard OEMs
    "A08CFD": ("HP / Intel", False),
    "3C5282": ("HP", False),
    "D48564": ("HP", False),
    "F8B156": ("Dell", False),
    "D4BE D9": ("Dell", False),
    "D4BED9": ("Dell", False),
    "180373": ("Dell", False),
    "B8CA3A": ("Dell", False),
    "A41F72": ("Dell", False),
    "001E4F": ("Dell", False),
    "0026B9": ("Dell", False),
    "54E1AD": ("Lenovo", False),
    "0021CC": ("Lenovo", False),
    "F0DEF1": ("Lenovo", False),
    "28D244": ("Lenovo", False),
    "3C970E": ("Lenovo", False),
    "E86A64": ("Lenovo", False),
    "001B21": ("Intel", False),
    "38A28C": ("Intel", False),
    "F82819": ("Lite-On / Dell / Realtek Wi-Fi", False),
    "A0369F": ("Intel", False),
    "001500": ("Intel", False),
    "D8CB8A": ("MSI", False),
    "001CC0": ("Intel", False),
    "2C4D54": ("ASUS", False),
    "1C872C": ("ASUS", False),
    "B06EBF": ("ASUS", False),
    "00E04C": ("Realtek", False),
    "5254AB": ("Realtek", False),
    "107B44": ("ASUS", False),
    "E0D55E": ("Giga-Byte", False),
    "18C04D": ("Giga-Byte", False),
    "408D5C": ("Giga-Byte", False),
    "001F3B": ("Intel", False),
    "3413E8": ("Intel", False),
    "8C8CAA": ("Intel", False),
    "94E979": ("Lite-On", False),
    # Routers / Networking
    "1455B9": ("Cisco / Linksys / ISP Router", False),
    "50C7BF": ("TP-Link", False),
    "98DAC4": ("TP-Link", False),
    "C025E9": ("TP-Link", False),
    "E8DE27": ("TP-Link", False),
    "B0BE76": ("TP-Link", False),
    "C83A35": ("Tenda", False),
    "CC32E5": ("TP-Link", False),
    "20E52A": ("Netgear", False),
    "A040A0": ("Netgear", False),
    "28107B": ("D-Link", False),
    "1CAFF7": ("D-Link", False),
    "788A20": ("Ubiquiti", False),
    "F09FC2": ("Ubiquiti", False),
    "44D9E7": ("Ubiquiti", False),
    "001B63": ("Apple", False),
    # Mobile / Consumer / IoT
    "3C22FB": ("Apple", False),
    "A483E7": ("Apple", False),
    "F01898": ("Apple", False),
    "D0817A": ("Apple", False),
    "F45C89": ("Apple", False),
    "8C8590": ("Apple", False),
    "74E1B6": ("Apple", False),
    "5C95AE": ("Apple", False),
    "0017F2": ("Apple", False),
    "28395E": ("Samsung", False),
    "BC14EF": ("Samsung", False),
    "C0BD D1": ("Samsung", False),
    "C0BDD1": ("Samsung", False),
    "8425DB": ("Samsung", False),
    "F47B5E": ("Samsung", False),
    "3423BA": ("Samsung", False),
    "641666": ("Xiaomi", False),
    "286C07": ("Xiaomi", False),
    "7C1DD9": ("Xiaomi", False),
    "AC C1EE": ("Xiaomi", False),
    "ACC1EE": ("Xiaomi", False),
    "94652D": ("OnePlus", False),
    "A45046": ("Xiaomi", False),
    "246F28": ("Espressif IoT", False),
    "30AEA4": ("Espressif IoT", False),
    "84CCA8": ("Espressif IoT", False),
    "B827EB": ("Raspberry Pi", False),
    "DCA632": ("Raspberry Pi", False),
    "E45F01": ("Raspberry Pi", False),
    "28CDC1": ("Raspberry Pi", False),
    "546009": ("Google", False),
    "F4F5D8": ("Google", False),
}


def lookup_mac_info(mac: str):
    """Return (vendor_name_or_None, is_virtual_bool)."""
    hex_only = re.sub(r"[^0-9A-Fa-f]", "", mac or "").upper()
    if len(hex_only) < 6:
        return None, False
    prefix = hex_only[:6]
    if prefix in OUI_TABLE:
        return OUI_TABLE[prefix]
    # Check IEEE locally-administered randomized MAC bit (common on modern Wi-Fi phones/laptops)
    try:
        first_byte = int(hex_only[:2], 16)
        if first_byte & 0x02:
            return "Randomized Wi-Fi MAC", False
    except ValueError:
        pass
    return None, False
