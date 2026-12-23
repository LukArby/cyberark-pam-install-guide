# Installation overview

[Home](../README.md)

The installation order, and the minimum checks to complete before starting a CyberArk PAM Self-Hosted deployment.

## Three ways to install

The official Installation Overview describes three scenarios:

1. **Manual.** The granular approach. **The Digital Vault is always installed manually**, for security reasons, in an environment with strictly controlled access.
2. **Automated.** CyberArk ships ready-made scripts (for example `PAM-Setup.ps1` in the *InstallationAutomation* folder) for unattended installation of the other components (PVWA, CPM, PSM, PTA). It is the recommended method for enterprise environments.
3. **Cloud-native.** For public clouds (AWS, Microsoft Azure) there are dedicated delivery processes based on templates (CloudFormation, Terraform).

## Installation order

The components depend on each other in a precise way. Following the order avoids registration and configuration errors.

### Phase 1: Vault and initial administration

1. **Digital Vault.** The core of the deployment. Every other component depends on it. [Vault guide](01-vault.md)
2. **Disaster Recovery (DR) Vault.** Keeps the service running when the primary Vault is unavailable. [DR Vault guide](02-vault-dr.md)
3. **PrivateArk Administrative Client.** The administrative interface for initial tasks and advanced Vault management. In this guide it goes on an authorized administrative jump server, not on the Vault server. [PrivateArk Client guide](13-privateark-client.md)

### Phase 2: Interface and management

4. **Password Vault Web Access (PVWA).** The web interface authorized users use to reach credentials and request privileged sessions. [PVWA guide](04-pvwa.md)
5. **Central Policy Manager (CPM).** Verifies, changes and reconciles passwords on target systems and writes the result back to the Vault. [CPM guide](05-cpm.md)

### Phase 3: Session isolation

6. **Privileged Session Manager (PSM).** Isolates and records Windows, RDP and web privileged sessions, so credentials are not exposed directly. [PSM guide](06-psm.md), [PSM for web applications](06b-psm-web-apps.md)
7. **Privileged Session Manager for SSH (PSMP).** Handles and records SSH sessions to Linux and Unix systems. [PSMP guide](07-psmp.md)

### Phase 4: Analytics and alerts

8. **Privileged Threat Analytics (PTA).** Watches the use of privileged accounts and reports possible abuse, Vault bypass or anomalous behaviour. [PTA guide](08-pta.md)

## General and security requirements, before you start

- [ ] **Vault isolation.** The Primary Vault and DR Vault servers sit in a restricted network, in a **workgroup**. Do not join them to Active Directory.
- [ ] **Console access.** Direct console access to the Vault server (vSphere, iLO, Hyper-V console), and physical or virtual access to the Master and Operator key media.
- [ ] **License.** The CyberArk `.lic` file is available.
- [ ] **Installation packages.** Downloaded only from the official CyberArk Marketplace (Software, PAM - Self-Hosted).
- [ ] **Network map and FQDNs.** Names, static IPs and FQDNs defined before installing.
- [ ] **TLS certificates.** Prepared for the components that need secure communication (PVWA, PSM, PTA and others as applicable).
- [ ] **PrivateArk Client.** A dedicated administrative jump server is planned; do not install the client on the Vault.
- [ ] **Changes and security approvals.** Firewall rules, EDR/AV exceptions, certificates and service accounts approved.
- [ ] **Operations plan.** Backup, DR, monitoring, logging and escalation contacts defined.

### Extended pre-installation checklist

| Area | Check |
|------|-------|
| Version | PAM Self-Hosted version chosen; compatibility between Vault, PVWA, CPM, PSM, PSMP and PTA verified |
| Installation | Official packages, license and keys available in a secure repository |
| Network | Static IPs, routing, firewall, NTP, SMTP, SIEM and administrative access documented |
| Security | Vault and DR in a workgroup, dedicated servers, controlled console access, hardening planned |
| Identity | Local accounts, initial Vault users, AD/LDAP groups and MFA defined |
| Certificates | CA, CN/SAN, expiry dates and chain of trust verified for PVWA, PSM, PTA and other components |
| Operations | Start/stop runbook, backup, restore test, DR test and patching approved |

Where requirements, ports or sizing depend on the release, check the official documentation of the version in use.

## Component consistency check (install and smoke test)

This matrix helps to check that the installation sequence is consistent and that every component has a minimal working test.

| Component | Depends on | Suggested method | Minimal smoke test |
|-----------|------------|------------------|--------------------|
| Vault | nothing | manual | Vault services running; port 1858 listening; no blocking errors in the logs |
| DR Vault | Vault | manual | replication active; no critical errors in the PADR log; failover test documented |
| PrivateArk Client | Vault/DR, jump server | install on the administrative jump server | login succeeds; administrative safes open; Authorized Interfaces policy checked |
| PVWA | Vault/DR | manual or automation | `https://<PVWA>/PasswordVault` opens; health endpoint reachable; authentication works |
| CPM | PVWA, Vault/DR, targets | automation preferred | Verify and Change succeed on a test account |
| PSM | PVWA, Vault/DR | manual or automation | an RDP or web session is recorded; the recording is uploaded; AppLocker consistent |
| PSMP | Vault/DR | automation (check the release) | PSMP service running; a test SSH session is tracked |
| PTA | Vault/DR, PVWA | manual or automation (depends on the release) | PTA health OK; PVWA integration active; a test alert reaches the SOC or SIEM |
| Satellite Vaults | Primary and DR already running | manual (depends on the design) | Satellite registered; synchronization and Vault priority validated |

## Firewall openings at a glance

For the first request to the network team. The detailed tables are in each component's chapter.

| Component | Minimum openings to plan |
|-----------|--------------------------|
| Vault | CyberArk components and the administrative jump server to the Vault on `TCP/1858`; Vault to NTP, SMTP, SIEM/syslog and LDAP/LDAPS if used |
| DR Vault | DR to Primary on `TCP/1858` (replication, pull); Primary to DR on `TCP/1858` for failback; components to DR on `TCP/1858` for failover; NTP, syslog and SMTP as designed |
| PVWA | users or load balancer to PVWA on `TCP/443`; PVWA to Vault/DR on `TCP/1858`; a `TCP/80` redirect only if approved |
| CPM | CPM to Vault/DR on `TCP/1858`; CPM to PVWA on `TCP/443`; CPM to targets on the ports of the managed platforms |
| PSM | users to PSM on `TCP/3389`, or to a gateway on `TCP/443`; PSM to Vault/DR on `TCP/1858`; PSM to targets on RDP, SSH, HTTPS or application ports |
| PSMP | users to PSMP on `TCP/22`; PSMP to Vault/DR on `TCP/1858`; PSMP to SSH targets on `TCP/22` or a custom port |
| PTA | PTA to Vault/DR on `TCP/UDP 1858`; Vault to PTA on `UDP/11514` (syslog); PTA and PVWA both ways on `TCP/443` |
| PrivateArk Client | administrative jump server to Vault/DR on `TCP/1858` |
| Integrations | Vault/DR to LDAP/LDAPS, SMTP, syslog and NTP, for the enterprise services you enable |
| Vault utilities | PAReplicate/EVD server to Vault/DR on `TCP/1858`; PARClient to the Vault on `TCP/9022` if the Remote Control Agent is installed |

Use the matrix as a project baseline: the final ports depend on the release, custom configuration, load balancers, proxies, HA/DR and target platforms.

### Where this guide differs from the official flow

1. The CyberArk documentation has the PrivateArk Client installed on the Vault in the general flow.
2. This guide keeps the stricter choice: install it on an administrative jump server, not on the Vault.
3. The CyberArk documentation places PTA on a dedicated UNIX server in a virtual environment.
4. The CyberArk documentation lists PSM for SSH among the automated deployments, not in the classic manual method.

Go on to the [Vault](01-vault.md) only after the preliminary checks are done and the required reboots are planned.
