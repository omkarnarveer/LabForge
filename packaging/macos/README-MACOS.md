# LabForge — macOS Support Guide (Intel & Apple Silicon Macs)

LabForge supports mixed **Windows, Linux, and macOS** computer labs using the real, Apple-supported mechanisms for each architecture:

- **Intel Macs:** HTTP Recovery / NetBoot + DMG/ASR restore + automated `macos-setup.sh` post-boot provisioning.
- **Apple Silicon Macs (M1/M2/M3/M4):** Apple blocks standard third-party PC PXE boot in hardware. Use **Apple Configurator 2 DFU Restore** with a local `.ipsw` image + enroll Macs via **Apple School/Business Manager & MDM**, then apply LabForge's generated `.mobileconfig` and `macos-setup.sh` (`/api/answers/<job_id>/<mac>/macos-setup.sh`) to automate hostname assignment, admin user setup, and silent `.pkg` installs.
- **Selecting macOS Images:** Use **Images & Software -> Browse on Master PC** to select `.dmg` or `.ipsw` files directly in place (zero upload/copying).
