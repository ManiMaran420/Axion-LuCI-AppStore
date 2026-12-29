# Native application controls — TEST only

The IRQbalance adapter implements its upstream general settings against Ubuntu Noble's own `irqbalance.service`. It uses the installed native daemon, not OpenWrt binaries. It supports interrupt monitoring, enable/disable, cache depth, sample interval, exclusion of online CPUs and existing IRQ numbers, and debug logging. The native daemon is an explicit prerequisite (`sudo apt install irqbalance`); installing an observer will not activate a service. See the [Noble daemon manual](https://manpages.ubuntu.com/manpages/noble/man1/irqbalance.1.html).

Use the administrator's local App Store session, `sudo axion-appstore`, and Configure IRQbalance on the installed partial port, or use `sudo axion-app-control status`, `sudo axion-app-control apply` (JSON settings on stdin), and `sudo axion-app-control rollback`. Example settings, only after checking the board's current status:

```json
{"enabled":true,"deepestcache":2,"interval":10,"banned_cpulist":[],"banirq":[],"debug":false}
```

The controller allows exactly one service and one owned drop-in. It refuses locally modified native defaults, other drop-ins, container hosts, absent dependencies, nonstable service states, unsupported CPU/IRQ values and unexpected requests. It writes `/etc/systemd/system/irqbalance.service.d/90-axion.conf` only and keeps a root-only transaction at `/var/lib/axion-control/irqbalance.json`. It retains the native unit's sandbox. Startup failure restores the previous drop-in and service state. If interrupted, the next control request refuses further changes until rollback. Manual rollback refuses external changes. The rollback restores one saved state, not hardware IRQ affinities byte-for-byte; recovery after power loss requires administrator action. Removing the application through the store requires restoring the native configuration first. Do not remove it through DPKG with active managed settings; recover first.

This is not certification of every upstream feature or physical hardware. The ACTF target report only detects availability, not writes. The CI test exercises the actual installed daemon on a disposable Noble ARM64 runner, not the BPI-R3 Mini. All other apps require separate reviewed write/control mappings and tests. Storage/Docker remain Nexus Hub owned; network/modem/firewall require additional checkpoint and conflict checks before write support.
