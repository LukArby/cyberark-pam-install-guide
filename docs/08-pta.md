# PTA

[Home](../README.md)

Privileged Threat Analytics: monitoring, anomaly detection and integration with the company's security programme.

Troubleshooting runbook: [PTA 15.2 `Disconnected` after an upgrade: replacing the TLS certificate and trusting it on PVWA](08a-pta-tls-certificate.md).

## What PTA is

**PTA** analyses how privileged accounts are used and reports possible abuse, Vault bypass or anomalous activity. It must be integrated with the SOC and SIEM model and with an alert handling process.

Examples of what it can detect:

- credential sharing
- privilege escalation
- anomalous access
- suspicious commands
- lateral movement

Features, supported appliances, integrations and requirements change between releases. Check the official documentation of the version in use.

## Architecture

Planning PTA is not just "install and enable". Depending on how critical the environment is, the design can include:

- the PTA server
- PTA Disaster Recovery
- PTA Windows Agents

According to the CyberArk documentation, PTA runs on a dedicated UNIX server in a virtual environment.

## Prerequisites

- A dedicated, virtualized PTA server, sized on the official requirements.
- Approved connectivity to Vault, DR Vault and PVWA on the required ports.
- Certificates and host names defined.
- SIEM and SOC integration planned, if used.
- A registration account and permissions created on the principle of least privilege.
- An alert handling procedure: owner, SLA, severity and escalation channels.
- NTP, DNS and time synchronization checked before going live.

### PTA network flows (baseline)

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| PTA | Vault | 1858 | TCP/UDP | PTA communication with the Vault |
| PTA | DR Vault | 1858 | TCP/UDP | continuity after a DR failover |
| Vault, DR Vault | PTA | 11514 | UDP (syslog) | the Vault sends events to PTA over syslog (`[SYSLOG]` in `DBParm.ini`, translator `PTA.xsl`); PTA also accepts 514 and 8514 |
| PTA | PVWA | 80/443 | TCP | enabling and integrating PTA with PVWA (REST API) |
| PVWA | PTA | 443 | HTTPS | PVWA queries PTA to show security events and scores |
| Administrators, SOC | PTA console | 443, 8443 (80 and 8080 redirect) | HTTPS | administrative access or alert review, if used |
| PTA | Global Catalog server | 3268/389, or 3269/636 for LDAPS | TCP | directory lookups, if used |
| Administrators | PTA | 22 | SSH/SFTP | appliance management, from administrative subnets only |
| PTA Windows Agents | PTA | see the agent's documentation | TCP/TLS | only with the Windows agents (events from domain controllers and members) |
| PTA primary | PTA DR, and back | 27017, 22 | TCP | MongoDB replication and sync between primary and secondary PTA, if PTA DR is in the design |
| PTA | SIEM, SOC, ticketing | 514, 443 or custom | UDP/TCP/HTTPS | event forwarding or operational integrations |
| PTA | SMTP relay | 25/587 | TCP | email alerts, if used |
| PTA | NTP, DNS | 123, 53 | UDP/TCP | time and name resolution |

The ports can be customized in the platform. Check the official documentation of the version in use.

## Installation

### Phase 1: Deploy the PTA virtual machine

1. Import the PTA image from the release package (OVA/OVF or the equivalent format the documentation indicates).
2. Assign CPU, RAM, disk and NICs following the official requirements.
3. Connect the VM to the network planned for talking to Vault, DR, PVWA and the monitoring systems.
4. Start the VM and complete the initial network configuration (IP, gateway, DNS, NTP, host name, time zone) from the operating system console.

### Phase 2: Application bootstrap

1. Log in to the PTA administrative console following the release's procedure.
2. Complete the platform initialization (base parameters, certificates, a local administrative account if required).
3. Apply any PTA update or fix pack in the project baseline before registering.

### Phase 3: Registration with CyberArk

1. Register PTA with Vault and DR Vault, with a dedicated account and the minimum privileges required.
2. Check reachability and trust towards PVWA.
3. Enable PTA from PVWA and check that the component shows as working in the health check.

### Phase 4: Enterprise extensions

1. Configure PTA DR if RTO and RPO call for it.
2. Enable the PTA Windows Agents only where the design requires them and the release supports them.
3. Configure the SOC and SIEM integration and the alerting channels.
4. Run end-to-end tests (event, alert, ticket, audit evidence) before going live.

Do not use shared credentials or hardcoded passwords in scripts. Use secure prompts or protected credential files where the documentation provides for them. The exact names of PTA menus, scripts and commands can vary between releases.

## Configuration

In PVWA:

1. **Administration, Options, Threat Analytics**
2. **Enable PTA**

The base rules ship with the product. Before changing thresholds or disabling rules, open a change and document the impact on detection and false positives.

## Integrating PTA with PVWA, in detail

This phase needs care: it depends on the network, TLS trust, registration with Vault and DR, and the options of the release.

### Prerequisites specific to the integration

1. PVWA working and reachable over HTTPS.
2. PTA installed and reachable from the PVWA segment.
3. Vault and DR reachable from PTA on the configured CyberArk port.
4. Certificates, CA chain and host names consistent between PTA, PVWA and DNS.
5. A Vault account dedicated to PTA with the minimum privileges the release's official procedure requires.

### Suggested sequence

1. From the PTA node, complete the registration with Vault and DR using the approved parameters: `VaultAddress`, `VaultPort`, `VaultUser`, and any TLS parameter required.
2. From the PTA node, validate reachability of PVWA: HTTPS on PVWA's FQDN, and the certificate with its chain of trust.
3. In PVWA, enable PTA: **Administration, Options, Threat Analytics, Enable PTA**.
4. Enter the parameters the release asks for: PTA endpoint, protocol and port, and any integration credential or token.
5. Save and check the component's state on the system health page.
6. Run end-to-end tests: a test event, the alert in PTA, delivery to email, SIEM or ticketing.

### Quick technical checks, before and after

From the PTA server:

```bash
curl -vk https://<PVWA_FQDN>/
nslookup <PVWA_FQDN>
```

From an authorized Windows server, or the PVWA node:

```powershell
Test-NetConnection -ComputerName <PTA_FQDN_OR_IP> -Port 443
Test-NetConnection -ComputerName <VAULT_FQDN_OR_IP> -Port 1858
```

### Frequent errors

| Symptom | Likely cause | Action |
|---------|--------------|--------|
| PTA not visible or not enableable in PVWA | incomplete PTA registration with Vault or DR | repeat the registration and read the PTA logs |
| Enable PTA fails | PTA endpoint unreachable, or TLS not trusted | check routing, firewall, certificates, CA chain |
| Alerts do not reach the SOC | email or SIEM integration not completed | check severity mapping, destinations and a test delivery |
| Degraded health | PTA services only partly running | check the PTA services, disk space and application logs |

### Minimal operational integration

1. Name a PTA application owner and a SOC owner.
2. Define severities and their mapping to the ticketing system.
3. Configure log retention, configuration backup and an update policy.
4. Validate technical monitoring (PTA health) and security monitoring (the alert pipeline).

## Alerts

Configure email and/or the SOC integration:

1. **Threat Analytics, Email Settings**
2. Enter the SMTP relay
3. Check delivery, severity and routing of the alerts

## Operations

| Activity | Suggested frequency | Notes |
|----------|---------------------|-------|
| PTA health check | daily | services, disk space and connectivity |
| Review of critical alerts | daily | correlate with SIEM and ticketing |
| Threshold tuning | monthly, or after an incident | needs security approval |
| SIEM and email integration test | quarterly | document the result and the owner |
| Review of excluded users | monthly | avoid permanent exclusions without a reason |

## Post-installation validation

| Check | Expected |
|-------|----------|
| PTA health | services working, no critical error |
| Vault and DR connectivity | sessions to port 1858 up and stable |
| PVWA integration | PTA visible and enableable in the administrative options |
| Alert pipeline | a test event received by email, SIEM or ticketing |
| Operations | triage runbook and ownership approved |

## Checklist

- [ ] PTA installed
- [ ] PTA enabled
- [ ] Rules active
- [ ] Alerts configured
- [ ] SOC and SIEM integration checked
- [ ] Alert triage runbook approved
- [ ] PTA DR plan defined, if required
- [ ] End-to-end alert test completed
- [ ] Network check on the PTA ports completed

## Official references

- [PTA installation](https://docs.cyberark.com/pam-self-hosted/latest/en/content/landing%20pages/lp_threatanalyticsinstall.htm)
- [PTA network requirements](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pta/pta-network-requirements.htm)

Run PTA as an enterprise security control: logging, tuning and response must be traceable.
