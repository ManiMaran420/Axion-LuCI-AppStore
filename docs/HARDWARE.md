# Armbian owns the hardware

Axion apps may read inventory. Only Armbian supplies the bootloader, kernel, device tree, drivers and firmware. No apps write boot media, APST parameters, modem settings or eMMC timing. No OpenWrt binary, kernel image, module, firmware blob, BL2, FIP, DTB or U-Boot payload is imported. The build uses a positive list of files and the policy scanner rejects other installation roots and unapproved maintainer scripts.

## BPI-R3 Mini acceptance checklist

Run `python3 -I /usr/lib/axion/hardware.py` before and after each kernel update. Keep raw device inventory private. For automatic inventory on boot and changes to /lib/modules, opt in with `sudo systemctl enable --now axion-driver-check.path axion-driver-check.service` and inspect `journalctl -u axion-driver-check`. Disable both before removing axion-compat. A restricted service may see less information than an administrator.

| MT7986A target | Physical evidence still required |
|---|---|
| Noble ARM64, 2 GB, 6.18 and later | Cold boot, memory pressure, recovery and update cycle |
| Samsung 256 GB | Compare negotiated bus width and HS200/HS400 timing against the same board before installation. Never force a mode. |
| Crucial P310 2 TB | Baseline APST parameter, repeated enumeration and sustained I/O |
| Dual 2.5 GbE and Wi-Fi 6 | Both links, traffic, reconnects and simultaneous AP clients |
| RM520N-GL | Cold enumeration, MBIM or QMI data session, recovery after power loss |
| Cooling and acceleration | Independent temperature comparison, fan response and actual accelerated traffic counters |

Module presence and vermagic checks do not prove operation. The driver map is advisory. Direct kmod dependencies are blocked, as are unknown packages and dependencies outside the approved profile. No automatic driver installation. The staging helper accepts only exact reviewed Armbian source commits and matching running kernel headers, builds serially outside the package tree and leaves modules for Armbian review. The review list starts empty. No driver build has been validated.

Axion-LuCI retains network, VPN, firewall and modem policy. Nexus Hub retains storage, Docker and NAS. The store starts no competing DHCP, firewall, modem or storage service. Network changes remain disabled until a single-owner transaction, configuration backups, rollback watchdog and physical recovery tests exist. The loopback server fails to bind if its port is busy.
