# ▲ Axion-LuCI-AppStore

**OpenWrt applications. Native Armbian power.**  
Axion OS · ARM64 · Ubuntu Noble · TEST

[Compatibility dashboard](https://github.com/ManiMaran420/Axion-LuCI-AppStore/tree/distribution) · [TEST downloads](https://github.com/ManiMaran420/Axion-LuCI-AppStore/releases) · [Automation](https://github.com/ManiMaran420/Axion-LuCI-AppStore/actions) · [Hardware gates](docs/HARDWARE.md)

![Axion store captured during ARM64 CI](https://github.com/ManiMaran420/Axion-LuCI-AppStore/releases/download/test-3-1/store.png)

## What runs today

| Package | Tested scope |
|---|---|
| axion-compat | Linux probes and optional kernel inventory |
| axion-appstore | Local catalogue, filters, APT versions, install and removal, session log and theme switch |
| axion-luci-app-irqbalance | Upstream CPU interrupt parser. No IRQ policy writes |
| axion-luci-app-hd-idle | Upstream disk identification function. No spin-down controls |

The two read-only ports adapt selected JavaScript functions. Neither includes the complete upstream application. Each ships original source and attribution under /usr/share/doc. The optional Axion-LuCI menu opens the local store. Integration with the private runtime and the physical BPI-R3 Mini remains unverified.

## Try a TEST build on a disposable Noble ARM64 system

Download the four .deb files and SHA256SUMS from the same GitHub prerelease into a new empty directory. Check the release source before installing. These checksums detect file corruption. Public APT distribution requires a separately verified signing key.

```bash
mkdir pool
mv ./axion-*_arm64.deb pool/
grep '  pool/' SHA256SUMS | sha256sum -c - &&
  sudo apt install ./pool/*.deb
sudo axion-appstore
```

Forward the store from a workstation with `ssh -L 18861:127.0.0.1:18861 user@router`. Open http://127.0.0.1:18861 and enter the session key from the router. Keep the terminal open. The key expires with the session. The standalone download provides the installed views. APT version selection and reinstall require [an indexed repository](docs/RELEASE.md).

## Daily pipeline

Six official feeds → source pins and metadata → dependency and driver review → isolated package staging → policy scan → signed disposable APT → ARM64 and browser tests → TEST prerelease and dashboard. Permanent APT signing is conditional on authorized GitHub secrets. MAIN requires separate approval. No stable OS firmware.

Every discovered candidate is evaluated daily. Unknown patterns, license drift, unreviewed code and drivers are quarantined. No upstream Makefile is evaluated. The converter supports two profiles so far. The compatibility probes do not implement full UCI, ubus, rpcd, netifd or firewall4 emulation. Network and storage writes remain disabled.

## Acknowledgements

Special thanks to the [OpenWrt](https://github.com/openwrt), [ImmortalWrt](https://github.com/immortalwrt), [LuCI](https://github.com/openwrt/luci), [Armbian](https://github.com/armbian) and [Debian](https://www.debian.org/) communities. Independent project. Axion code uses Apache-2.0. Upstream copyrights, license terms and source histories remain with their respective projects.

## Recommended applications

[40 board-specific app recommendations and owners](docs/RECOMMENDED-APPS.md).
The store includes original category illustrations, searchable recommended apps, detailed proposed dependencies, source links, hardware requirements and compatibility labels. Only the tested partial ports can be installed from the store.

## Whole-catalogue assessment and native observers

[Full catalogue coverage and conversion requirements](docs/FULL-CATALOGUE.md). The catalogue groups every discovered name and preserves every upstream variant. A set of original native read-only observers expands coverage to service state and board/network telemetry. These have distinct package names ending in `-observer`; no full upstream application is claimed operational yet.

## Axion Compatibility Test Framework

[Read ACTF and board preflight instructions](docs/ACTF.md). Every discovered application receives a contract. The TEST package `axion-actf` provides `sudo axion-test-data` and an opt-in daily refresh timer.
