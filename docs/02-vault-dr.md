# Disaster Recovery Vault

[Home](../README.md)

The DR Vault, for service continuity and controlled recovery.

## 1. Purpose

The **DR Vault** replicates the content of the primary Vault and lets you restore the service when the Primary is unavailable. In a planned failover or an emergency, the DR is promoted following an approved procedure.

![Replication from the Primary to the DR, and failover](images/dr.svg)

*In normal operation the **Vault Disaster Recovery** service on the DR connects to the Primary on TCP/1858 and replicates data and metadata; the components point at the Primary and use the DR only after a failover.*

How replication works:

- **The DR connects to the Primary** (pull), with the DR user, on the same CyberArk port (TCP/1858 by default). There is no separate "replication port".
- On the DR the *PrivateArk Server* service stays **stopped** until promotion: while replicating, the DR does not serve clients.
- The components (PVWA, CPM, PSM, PSMP) have both the Primary and the DR in their `Vault.ini`: after an automatic or manual failover they connect to the promoted DR.

## 2. Prerequisites

| Resource | Minimum |
|----------|---------|
| CPU | 4 cores |
| RAM | 8 GB |
| Disk | 100 GB |

Check sizing and requirements in the official documentation of the version in use.

Network:

- Replication: **TCP/1858** from the DR to the Primary (the configured CyberArk port; there is no port dedicated to replication).
- Latency and bandwidth: size them on topology and RPO/RTO.
- The DR follows the same isolation model as the Primary: workgroup, hardening, no Internet access.

### 2.1 Required firewall openings

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| DR Vault | Primary Vault | 1858 | TCP | replication (pull) and registration with the primary Vault, on the configured CyberArk port |
| Primary Vault | DR Vault | 1858 | TCP | needed after a failover, for the **failback** (the old Primary becomes the DR and replicates from the promoted DR) |
| Primary Vault | DR Vault, and back | none | ICMPv4 | mutual health check when automatic failover is on |
| PVWA, CPM, PSM, PSMP, PrivateArk Client | DR Vault | 1858 | TCP | access to the DR after a failover |
| PTA | DR Vault | 1858 | TCP/UDP | PTA integration with the DR, if used |
| DR Vault | SMTP relay | 25/587/465 | TCP | notifications in a DR scenario, if enabled |
| DR Vault | SIEM/syslog collector | 514 or a custom TLS port | UDP/TCP/TLS | logs during operation or failover |
| DR Vault | NTP server | 123 | UDP | time kept consistent with the Primary |

## 3. The DR user

On the Primary, from the PrivateArk Client, create the user the DR service replicates with:

| Field | Value |
|-------|-------|
| Username | `DR` (the default the installer expects), or `DR_<site>` |
| Password | `<DR_USER_PASSWORD>`, to be shared over a secure channel |
| Authentication | CyberArk (password) |

Permissions:

- Back up all Safes
- Restore all Safes

Group: **DR Users** (built in). Give this user no other privilege. Each Vault needs its own DR user: the Primary and the DR Vault must use different user names.

## 4. Installation

1. Install Windows, .NET and VC++ as for the Primary (same CyberArk version and patch level as the Primary).
2. Vault `Setup.exe`: in the *Vault Installation Mode* window choose **Standalone Vault installation**, as on the Primary. What makes this server a DR Vault is the Disaster Recovery application you install next.
3. Use the **same keys** as the Primary (Server Key, Recovery Keys): the DR must be able to read the same encrypted database.
4. If the architecture also includes Distributed Vaults or Satellites, check the related options during the Primary's installation, for your release.
5. Handle hardening following the CyberArk procedure and your approved runbook.

### The DR application

After the first reboot, from the **Disaster Recovery** package (a folder separate from the Vault setup):

1. `Setup.exe` installs the DR application (`C:\Program Files (x86)\PrivateArk\PADR`).
2. Enter the Primary's address, port 1858, and the DR user's credentials.
3. At the end the **Vault Disaster Recovery** service starts and begins the full replication (`PADR.ini` in `PADR\Conf`, logs in `PADR\Logs`). Open `PADR.log` and check that the installation succeeded and that a replication started straight away. How often it replicates afterwards is set by `ReplicateInterval` in `PADR.ini` (seconds).

## 5. Promotion

If the Primary is unavailable and the failover is approved:

1. On the DR, open `C:\Program Files (x86)\PrivateArk\PADR\Conf\PADR.ini` and set:

```ini
EnableFailover=No
ActivateManualFailover=Yes
EnableDBSync=Yes
```

2. Save the file and restart the **Vault Disaster Recovery** service.
3. The service then runs the failover by itself: it synchronizes the database with the Primary (that is what `EnableDBSync` asks for), starts the Vault service on the DR so that it becomes the active Vault, starts ENE, and stops the DR service.
4. Check that PVWA, CPM and PSM have attached to the DR (their `Vault.ini` must already contain the DR's address).

This is the official ["predefined DR failover"](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pasimp/initiating%20a%20predefined%20dr%20failover.htm) procedure. In a cluster, `PADR.ini` is on the shared storage and the service is set offline in the cluster utility first.

With `EnableFailover=Yes` the DR promotes itself when it loses the Primary. Decide in the design which of the two behaviours you want, and write it down: an automatic failover caused by a network cut leaves you with two active Vaults.

**Failback.** After the failover the promoted DR is the active Vault. To go back: install or reconfigure the DR application on the old Primary, pointing at the promoted DR; wait for a full replication; then swap the roles in the agreed window. Until you fail back, the environment runs **without a DR**. Always check the steps in the official documentation of the version in use before running them in production.

## 6. Troubleshooting

Check the log:

```powershell
Get-Content -Path "C:\Program Files (x86)\PrivateArk\PADR\Logs\PADR.log" -Tail 50 -Wait
```

The log says when a replication ends and whether it succeeded. Errors usually point at the DR user's credentials, at port 1858, or at keys that do not match the Primary's.

The first replication can take several hours. Do not interrupt it without reading the logs and getting approval.

## Checklist

- [ ] The Primary works
- [ ] DR user created
- [ ] DR installed
- [ ] Replication active
- [ ] Failover and failback test documented

## Official references

- [Install the DR Vault](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/disaster-recovery-installation.htm)
- [Disaster Recovery Vault (concepts and failover)](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pasimp/cyberark-disaster-recovery-vault.htm)

Run DR tests periodically, on the approved operations calendar.
