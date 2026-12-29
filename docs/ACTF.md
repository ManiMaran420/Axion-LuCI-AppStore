# Axion Compatibility Test Framework (ACTF)

The native architecture is fixed: Axion-LuCI owns network/system controls; Nexus Hub owns storage/application controls; the Axion compatibility layer uses RPC, ubus, D-Bus and native APIs; Armbian owns systemd, NetworkManager, ModemManager, nftables, Docker, APT, the Linux kernel and all hardware drivers.

The daily pipeline regenerates 16-stage contracts for every distinct upstream application, including exact source references, dependencies, literal file paths, candidate read/write operations, RPC labels and explicit versus inferred kernel capabilities. Static scanning is bounded and cannot discover arbitrary dynamic paths or every operation. No untouched upstream app is declared operational. The registry maps every currently discovered kmod to candidate kernel symbols and module names. New unmapped requirements are flagged. Missing modules are staged only from reviewed compatible source against the exact Armbian kernel; the build never installs an OpenWrt kernel, module or DTB.

The ARM64 CI tests native packages via signed disposable APT, uses strace for the reviewed read-only observer profiles, checks for protected-path write attempts and executes an isolated state/rollback fixture. The fixture is a test of the rollback mechanism idea; it is not evidence that individual upstream applications support writes. Source scans and traces do not replace per-operation security review or hardware validation.

## On the board

The TEST image can preinstall the validated partial ports and observers together with the catalogue, ACTF and test script. No observed daemon is started merely by installing its observer. The timer can refresh a protected local report after boot and daily; the manual refresh is:

```sh
sudo axion-test-data
sudo cat /var/lib/axion-actf/latest.json
```

For a read-only stdout report without persisting it, use `axion-test-data --stdout`. The report excludes identifiers such as MAC addresses, ICCIDs, IMSIs, IMEIs, serial numbers, IP addresses, network names and credentials. It contains candidate driver availability, board/driver information, eMMC observed timing when visible, NVMe capacity/APST, USB modem enumeration, thermal and aggregate traffic samples, installed Axion versions and per-app readiness. No network upload, module loading, firmware writes, storage changes or service changes occur.

Treat the report as preflight evidence only. Benchmarking, live network/control tests, modem/SMS behavior, cooling and reboot/recovery still need physical testing. A later kernel must pass the same preflight.

Schema 2 also exercises installed, reviewed observer profiles on the target and records only package presence, service state and whether each native probe returned data. Shared probes are cached and a 45-second admission budget prevents unbounded repeated work on the 2 GB board. Pending/profile-error/budget-exhausted results are explicit. The report never copies raw modem output, route data, SSIDs, serials or other observer values. `--quick` skips per-app read probes. No fixture or read-only result certifies a real control operation.
