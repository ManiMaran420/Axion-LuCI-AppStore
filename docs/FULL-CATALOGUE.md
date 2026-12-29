# Application coverage and conversion requirements

All discovered upstream package variants are retained. The unique catalogue groups duplicate names and references each exact commit, license and dependency list. A dependency assessment identifies potential native packages in the Noble ARM64 builder's APT index, compatibility-adapter requirements, optional build conditions and Armbian driver requirements. Merely finding a Debian package does not prove runtime compatibility.

The two original partial-source ports remain separate from the native observer family. Each observer is an original Axion read-only application, shipped as an independent `axion-luci-*-observer` Debian package containing only a fixed profile. It reports package and service state and, where supported, native measurements. Examples include ModemManager device detection and selected signal/model fields, interface counters, thermal sensors, routes, disk identity, qdisc and time synchronization. Observer packages never install the observed daemon, start services, load modules, modify the firewall, send SMS or change settings. Unavailable data is displayed as unavailable. Do not interpret an observer as an operational port of the corresponding LuCI application.

## Full port requirements

For every app, implement and review the native backend, configuration ownership, UI, dependency install plan, allowed operations, backups and recovery, then test on ARM64. Applications with OpenWrt-specific kernel or firmware functionality may require a native equivalent or remain incompatible. A single kernel from Armbian is mandatory.

The first development order is modem and network controls, firewall/DHCP/DNS, VPN, and platform-specific monitoring. Storage and container management remain owned by Nexus Hub. After software testing, physical BPI-R3 Mini tests remain a separate release gate. Never promote a partial reader to full-port status.

## TEST verification

The daily workflow builds the reviewed observer package set and the original partial ports, checks payload policy, performs signed disposable APT installation/removal of the full observer batch, exercises each profile without root privileges, verifies restricted API access and tests catalogue filtering in Chromium. The public dashboard records each observer's test scope and counts. Permanent repository signing is still conditional on authorized GitHub secrets.

The migration queue is refreshed from a bounded static scan of source code and metadata. It records references to UCI, RPC, process execution, init scripts, network and firewall control, package management, boot and kernel operations, hardware access, storage changes and ACLs. The queue prioritizes the board's core applications and flags potential ownership and safety issues. Static matches are leads for review, not proof of executable behavior or complete vulnerability detection.

## Installing a small TEST subset

The permanent signed TEST feed must be provisioned before APT can install new packages directly from the UI. Until then, download `axion-compat`, `axion-appstore` and only the individual observer or partial-port packages you need from one TEST prerelease. Verify their hashes against its SHA256SUMS and install those local Debian packages with APT on an ARM64 test system. The store can open installed observers and remove them through APT; it does not fetch unknown upstream packages or automatically add external vendor repositories.
