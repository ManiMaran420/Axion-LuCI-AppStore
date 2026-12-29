# BPI-R3 Mini application plan

![Original category illustrations](../appstore/assets/categories.webp)

This catalogue lists 40 recommended capabilities. Native dependencies are proposed and may need verification. Some existing services are managed by Axion-LuCI, Armbian or Nexus Hub. A listing does not mean that the application is installable. Only two partial read-only ports currently pass testing. See the [living dashboard](https://github.com/ManiMaran420/Axion-LuCI-AppStore/tree/distribution). Install only validated packages.

| Application | Priority | Configuration owner | Proposed native dependency | Role |
|---|---|---|---|---|
| Ethernet Manager | core | Axion-LuCI | network-manager, iproute2, ethtool | Two 2.5 GbE interfaces on MT7986A with readback and rollback. |
| Wi-Fi 6 Manager | core | Axion-LuCI | hostapd, iw, wireless-regdb | Use the Armbian mt76 driver and preserve regulatory settings. |
| 5G Modem Manager | core | Axion-LuCI | modemmanager, libqmi-utils, libmbim-utils | Quectel RM520N-GL on MBIM or QMI with native modem ownership. |
| Cellular signal monitor | core | Axion-LuCI | modemmanager | Track NSA/SA signal and carrier performance. |
| SMS Manager | core | Axion-LuCI | modemmanager | Keep SIM messaging separate from network reconnect. |
| Modem band selection | optional | Axion-LuCI | modemmanager, libqmi-utils, libmbim-utils | Protect working B7/B3/n78 and modem recovery. |
| MBIM protocol | core | Axion-LuCI | modemmanager, libmbim-utils | RM520N-GL preferred current USB composition. |
| QMI protocol | optional | Axion-LuCI | modemmanager, libqmi-utils | Alternative to MBIM, with a single modem controller. |
| Firewall | core | Axion-LuCI | nftables | One managed ruleset coexisting with Docker. |
| DHCP Server | core | Axion-LuCI | dnsmasq | Serve the LAN only, avoid duplicate DHCP and DNS bind ports. |
| Unbound DNS | optional | Axion-LuCI | unbound | Alternative upstream DNS resolver, avoid port overlap. |
| DNS Ad Blocking | optional | Axion-LuCI | dnsmasq | Network-wide filtering without competing resolvers. |
| Dynamic DNS | optional | Axion-LuCI | ddclient | Remote access with explicit credentials and CGNAT awareness. |
| WireGuard VPN | core | Axion-LuCI | wireguard-tools | Low-overhead VPN for remote access to the router. |
| OpenVPN | optional | Axion-LuCI | openvpn | Compatibility with existing VPN infrastructure. |
| Tailscale | optional | Axion-LuCI | tailscale | Remote access behind carrier NAT. |
| Smart Queue Management | core | Axion-LuCI | iproute2 | Reduce bufferbloat on variable-speed 5G connections. |
| Multi-WAN failover | optional | Axion-LuCI | iproute2, iputils-ping | Coordinate 5G and Ethernet without competing route managers. |
| Bandwidth History | core | Axion-LuCI | vnstat, vnstati | Track 5G data allowance and wired traffic. |
| Performance Monitor | optional | Axion-LuCI | netdata | Use constrained retention for 2 GB RAM. |
| System Statistics | optional | Axion-LuCI | collectd, rrdtool | Use limited sampling and storage retention. |
| CPU Interrupt Monitor | core | Axion-LuCI | irqbalance | Current partial read-only port; future policy changes need testing. |
| Fan Control | core | Axion-LuCI | Existing Axion fan controller | Preserve inverted PWM and CPU/NVMe sensors. |
| CPU Frequency | optional | Axion-LuCI | linux-cpupower | Preserve thermal and clock constraints. |
| Board Health | core | Axion-LuCI | util-linux, nvme-cli, smartmontools, lm-sensors | Check HS200/HS400 and P310 APST without tuning automatically. |
| Link Health Watchdog | optional | Axion-LuCI | iputils-ping | Prevent repeated reboots or competing modem resets. |
| Wake on LAN | optional | Axion-LuCI | etherwake | Wake NAS or workstation on the LAN. |
| Network Neighbors | optional | Axion-LuCI | lldpd | Identify connected 2.5 GbE switches. |
| Time Synchronization | core | Armbian | chrony | Accurate logs, certificates and package verification. |
| Disk Identification | core | Nexus Hub | util-linux | Current read-only port; no NVMe spin-down. |
| Storage Manager | core | Nexus Hub | util-linux, parted, smartmontools | Protect 256 GB eMMC boot and 2 TB NVMe data. |
| SMB File Sharing | optional | Nexus Hub | samba | NAS access from Windows and Linux. |
| NFS File Sharing | optional | Nexus Hub | nfs-kernel-server | Share NAS storage with trusted clients. |
| Container Manager | core | Nexus Hub | docker.io, docker-compose-v2 | Avoid duplicate Docker daemon and port conflicts. |
| DLNA Media Server | optional | Nexus Hub | minidlna | Use existing NAS paths with read-only mounts where possible. |
| File Synchronization | optional | Nexus Hub | syncthing | Use NVMe capacity and protect application secrets. |
| UPS Monitor | optional | Armbian | nut | Protect router and NAS during power failures. |
| OS Updates | core | Armbian | apt, dpkg | Keep kernel updates with Armbian; never import WRT firmware. |
| Bootstrap Theme | optional | Axion-LuCI | axion-luci | Existing Axion-LuCI baseline theme. |
| Argon Theme | optional | Axion-LuCI | axion-luci | Validate static assets and login compatibility. |

## Next implementation order

1. Validate the existing Axion-LuCI runtime and fan control, native Ethernet and Wi-Fi with rollback.
2. Add read-only ModemManager telemetry, MBIM/QMI capability detection and SMS management with explicit sending.
3. Implement firewall, DHCP, DNS and VPN under one configuration owner.
4. Add traffic history, board health and other monitoring.
5. Integrate with Nexus Hub for disk, NAS and containers without duplicate service management.
6. Configure TEST signing and validate on physical hardware before MAIN.
