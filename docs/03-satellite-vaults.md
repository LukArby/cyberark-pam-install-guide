# Satellite Vaults

[Home](../README.md)

Distributed Vaults and Satellite Vaults, for multi-site scenarios.

## 1. When you need them

Satellite Vaults are worth evaluating when the environment needs distributed access, geographic resilience or lower latency towards remote sites. The choice belongs in the architecture design and must be approved by the CyberArk and security teams.

Topologies, limits, installation order and support for Satellite Vaults depend on the version. Check the official documentation of the version in use.

## 2. Prerequisites

- Version and patch level compatible with the Primary and DR Vault.
- A dedicated server, hardened consistently with the Vault role.
- Approved connectivity to the Primary and DR Vault, and to the components that will use the Satellite.
- DNS, certificates, routing, monitoring and backup planned.
- Failover, failback and synchronization tested in a controlled environment.

Do not assume domain, latency or sizing requirements without checking the official documentation of the version in use.

### 2.1 Required firewall openings

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| Satellite Vault | Primary/DR Vault | 1858 | TCP | registration, synchronization and CyberArk communication between Vaults |
| Primary/DR Vault | Satellite Vault | 1858 | TCP | management and synchronization flows, if the Distributed Vaults topology needs them |
| PVWA, CPM, PSM, PSMP, PrivateArk Client | Satellite Vault | 1858 | TCP | local access of the components to the Satellite, if configured |
| Satellite Vault | NTP server | 123 | UDP | time synchronization |
| Satellite Vault | SIEM/syslog collector | 514 or a custom TLS port | UDP/TCP/TLS | local logs to the SOC or SIEM, if used |
| Satellite Vault | SMTP relay | 25/587/465 | TCP | local notifications, if enabled |

Always validate direction and ports against the Distributed Vaults design of your release: not every topology needs the same flows.

## 3. Installation

### Primary

If the architecture includes Distributed Vaults, check during the Primary Vault's installation the option the documentation of your version indicates, for example:

```
[x] I'm planning to configure Distributed Vaults in the future
```

If the option is not in the initial design, a later migration can require extra work or a reinstallation.

### Satellite

1. A standard, clean installation of Windows Server.
2. `Setup.exe`: choose **Satellite Vault Installation**.
3. Enter the Primary's address and port 1858.
4. Reboot.

These are high-level steps. Do not run them in production without the runbook of the installed release.

## 4. Afterwards

The Satellite registers during its own installation (the wizard asks for the Primary's address and credentials). Then:

1. From a PrivateArk Client connected to the Primary, check that the Satellite appears among the distributed Vaults and that synchronization is active.
2. In the `Vault.ini` of the remote site's components (PVWA, CPM, PSM, PSMP) put the Satellite as the Vault of reference, with Primary and DR as fallback, following the Distributed Vaults design of the release.
3. In PVWA, under **System Health**, check that the components are connected to the expected Vault.

Check synchronization, Vault priority and client behaviour. If synchronization does not go as expected, read the logs before forcing manual operations.

## Checklist

- [ ] Primary installed with the Distributed option
- [ ] Satellite installed
- [ ] Registration completed
- [ ] Users synchronized
- [ ] Vault priority checked for PVWA, CPM, PSM and PSMP
- [ ] Controlled unavailability test run
- [ ] Operations runbook updated

## Official references

- [Install the Satellite Vault](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/installing-the-cyberark-satellite-vault.htm)

For distributed architectures, always validate topology and prerequisites against the official documentation of the version in use.
