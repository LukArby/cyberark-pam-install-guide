<p align="center">
<img src="assets/banner.svg" alt="cyberark-pam-install-guide: installing CyberArk PAM Self-Hosted, component by component" width="100%">
</p>

<p align="center">
<a href="https://github.com/LukArby/cyberark-pam-install-guide/actions/workflows/ci.yml"><img src="https://github.com/LukArby/cyberark-pam-install-guide/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<img src="https://img.shields.io/badge/license-MIT-3fb950" alt="MIT license">
<img src="https://img.shields.io/badge/CyberArk%20PAM-Self--Hosted-58a6ff" alt="CyberArk PAM Self-Hosted">
</p>

An unofficial, practical guide to **installing CyberArk PAM Self-Hosted**, component by component: what each piece is for, what to prepare, the installation steps, the firewall openings to ask for, how to check that it works, and where to look when it does not.

It does not replace the [official documentation](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/installationoverview.htm): it is the order, the checklists and the notes you want next to it.

> **Work in progress.** The chapters are being published in blocks. The table below says what is available.

![Architecture: users, components, the Vault network and the targets](docs/images/architecture.svg)

## Chapters

| Chapter | What it covers | Status |
|---------|----------------|--------|
| [Installation overview](docs/00-installation-overview.md) | order, prerequisites, smoke tests, firewall matrix | available |
| [Digital Vault](docs/01-vault.md) | preparation, the wizard step by step, keys, hardening | available |
| [Disaster Recovery Vault](docs/02-vault-dr.md) | replication, the DR user, promotion, failback | available |
| [Satellite Vaults](docs/03-satellite-vaults.md) | distributed Vaults for multi-site designs | available |
| [PVWA](docs/04-pvwa.md) | the web portal, authentication methods, high availability behind a load balancer | available |
| [CPM](docs/05-cpm.md) | staged installation, registration, platforms and safes, antivirus exclusions | available |
| [PSM](docs/06-psm.md) | RDS prerequisites and licences, AppLocker, connection components | available |
| [PSM for web applications](docs/06b-psm-web-apps.md) | Chrome and Edge connectors, WebDrivers, the 32-bit dispatcher | available |
| [PSMP](docs/07-psmp.md) | PSM for SSH on Linux, the RPM integrated mode | available |
| [PTA](docs/08-pta.md) | deployment phases, network flows, integration with PVWA, operations | available |
| [PTA: TLS certificate runbook](docs/08a-pta-tls-certificate.md) | `Disconnected` after an upgrade: certificate, chain and trust on PVWA | available |
| [Windows Defender and endpoint controls](docs/09-defender-hardening.md) | exclusions that are specific, approved and reviewed | available |
| [Enterprise integrations](docs/10-integrations.md) | LDAP, SMTP, SIEM and NTP | available |
| [Operations and advanced security](docs/11-operations-security.md) | safes, onboarding, the Vault managing itself, base runbooks | available |
| [Vault utilities](docs/12-vault-utilities.md) | PAReplicate, EVD, PARClient | available |
| [PrivateArk Client](docs/13-privateark-client.md) | the administrative client, on a jump server | available |
| [Upgrade 14.x to 15.2](docs/14-upgrade.md) | order, prerequisites, backup, gates and rollback | available |
| [Upgrade runbook](docs/14a-upgrade-runbook.md) | the step-by-step procedure for the change window, with gates to sign | available |

## Installation order

The DR environment is configured right after the Primary Vault, before adding the other components, so that replication works from the first steps.

```text
1. Primary Vault        first, manual installation only
2. PrivateArk Client    on an administrative jump server, not on the Vault
3. DR Vault             set up replication straight away
4. PVWA                 the web interface
5. CPM                  the password engine (needs PVWA)
6. PSM                  the session manager (needs PVWA)
7. PSMP                 optional (PSM for SSH)
8. PTA                  optional (threat analytics)
9. Satellite Vaults     optional (distributed architecture)
```

## Pre-installation checklist

- [ ] CyberArk PAM Self-Hosted version defined; components aligned with the official compatibility matrix
- [ ] Packages downloaded from the CyberArk Marketplace or an authorized channel
- [ ] License file, Master and Operator keys and their custody procedures available
- [ ] Static IPs, host names, FQDNs, DNS or hosts file and TLS certificates planned
- [ ] Vault and DR Vault planned in a workgroup, on an isolated network, with console access
- [ ] An administrative jump server planned for the PrivateArk Client and the authorized remote tools
- [ ] Firewall rules approved by the security team before installing
- [ ] Backup, DR, monitoring, logging and rollback plan approved
- [ ] Service accounts, AD/LDAP groups, SMTP, SIEM and NTP identified
- [ ] Any EDR or antivirus exception formally approved and documented

## Common prerequisites

**Supported operating systems**

- Windows Server 2016, 2019, 2022
- Windows Server 2025 (from version 15.2, on all Windows components)
- PSMP, the HTML5 gateway and PTA run on Linux (PTA as an appliance)

**Base software on Windows components**

- .NET Framework 4.8
- Visual C++ Redistributable 2015-2022 (x86 and x64)
- PowerShell 5.1 or later

**Ports at a glance**

| Flow | Port | Protocol | Notes |
|------|------|----------|-------|
| PVWA, CPM, PSM, PSMP, PrivateArk Client to Vault or DR Vault | 1858 | TCP | the default CyberArk port; it changes if customized |
| PTA to Vault or DR Vault | 1858 | TCP/UDP | as in the official "Network ports overview" table |
| Vault or DR Vault to PTA | 11514 | UDP (syslog) | Vault events to PTA, configured in `DBParm.ini`, section `[SYSLOG]` |
| PVWA and PTA, both ways | 443 | HTTPS | PVWA and PTA integration |
| DR Vault to Primary Vault | 1858 | TCP | DR replication: the same CyberArk port, there is no separate replication port |
| Users to PVWA | 443 | HTTPS | certificates from a trusted CA in production |
| Users to PSM | 443/3389 | HTTPS/RDP | depends on the access model and the gateway |
| PSM to Windows targets | 3389 | TCP | RDP to managed systems |
| PSMP to Linux and Unix targets | 22 | TCP | SSH to managed systems |
| CPM to targets | varies | TCP/UDP | depends on the managed platform: SSH, WinRM, SQL |
| Vault, DR, Satellite to SMTP | 25/587/465 | TCP | depending on the relay and its encryption |
| Vault, DR, Satellite to SIEM/syslog | 514 | TCP/UDP/TLS | if the SIEM integration is used |
| Components to NTP | 123 | UDP | time synchronization |

This is a planning table. Open only the approved flows and check the official ports for the installed release. Each chapter has its own detailed table: [Vault](docs/01-vault.md#26-required-firewall-openings), [DR Vault](docs/02-vault-dr.md#21-required-firewall-openings), [Satellite Vaults](docs/03-satellite-vaults.md#21-required-firewall-openings), [PVWA](docs/04-pvwa.md#24-required-firewall-openings), [CPM](docs/05-cpm.md#required-firewall-openings), [PSM](docs/06-psm.md#required-firewall-openings), [PSM for web applications](docs/06b-psm-web-apps.md#required-firewall-openings), [PSMP](docs/07-psmp.md#required-firewall-openings).

## Things to remember

- The **Vault** can only be installed manually.
- The **Vault is never at a lower version** than the components that use it: it is always upgraded first. Components can run at different versions within the [official compatibility matrix](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20sysreq/compatibility_component_versions.htm).
- For production, design the DR and, where needed, distributed architectures or Satellite Vaults.

## Scope and limits

- **A note on names.** The vendor's documentation is now published as *Idira Docs*, and its latest pages use the Idira name for the product and for some Windows services (for example "Idira Vault Disaster Recovery"). This guide keeps the names you still find in file paths, installers and most running systems. Where a service name here does not match what you see, look for the same name with the other brand.
- **Unofficial.** Not affiliated with, endorsed by or supported by CyberArk. CyberArk and its product names are their trademarks. CyberArk software is not included: you need your own license and access to the vendor's packages.
- Written as a study and reference guide. Version-specific details (ports, sizing, options of the wizard) change between releases: **check every step against the official documentation of the version you install**, and try it in a test environment first.
- Example values only: `192.0.2.x` addresses, placeholder names.
- Provided as is, without warranty.

## Validating the repository

```bash
python3 tests/check_repo.py      # links and anchors, example values, diagrams
```

The pictures have editable sources next to them (`docs/images/*.drawio`, for [draw.io](https://app.diagrams.net/)); both come from `python3 tools/make_diagrams.py`.

## License

[MIT](LICENSE).
