# Upgrade runbook, 14.x to 15.2

[Back to the README](../README.md) · [Back to the upgrade guide](14-upgrade.md)

The procedure to use during the change window: numbered steps, expected checks, decision gates to sign, and rollback scenarios. Read the [guide](14-upgrade.md) first; this document is the one you execute.

## Contents

1. [How to use this runbook](#1-how-to-use-this-runbook)
2. [Gate G0, pre-flight](#2-gate-g0-pre-flight)
3. [Primary Vault](#3-primary-vault)
4. [Active/passive cluster](#4-activepassive-cluster)
5. [DR Vault](#5-dr-vault)
6. [Satellite Vaults and utilities](#6-satellite-vaults-and-utilities)
7. [PVWA](#7-pvwa)
8. [CPM](#8-cpm)
9. [PSM, PSM web apps and PSMP](#9-psm-psm-web-apps-and-psmp)
10. [HTML5 Gateway and PTA](#10-html5-gateway-and-pta)
11. [Gate G7, security](#11-gate-g7-security)
12. [Gate G8, validation and closure](#12-gate-g8-validation-and-closure)
13. [Rollback](#13-rollback)
14. [Record of the window](#14-record-of-the-window)

## 1. How to use this runbook

**Change request:** `____________`  **Date:** `____________`  **Change manager:** `____________`

### The three times, to write on the whiteboard before starting

| Time | How it is calculated | Value |
|------|----------------------|-------|
| **T_end** | End of the window the change request authorizes | `______` |
| **T_rollback** | `T_end` minus the rollback RTO minus 30 minutes of communication | `______` |
| **T_alert** | `T_rollback` minus 60 minutes | `______` |

- At **T_alert** the change manager states the remaining time out loud: the team assesses whether the scope can still be completed.
- At **T_rollback** no further attempts are allowed: **the rollback starts**, however close the solution seems.

> **Warning.** The deadline is a time, not a judgment. At four in the morning, after six hours of work, "we are nearly there" is systematically optimistic. A time decided with a cool head is the only defence against that bias.

### The three irreversible moments: note the real time

| # | Moment | Cost of rolling back from there on | Real time |
|---|--------|------------------------------------|-----------|
| **1** | Application commit: Vault on 15.2, logon OK, a safe verified (G1) | Snapshot: 20 to 40 minutes | `______` |
| **2** | Reduced reversibility: first DR upgraded | Full restore: 1 to 3 hours | `______` |
| **3** | Operational deadline, `T_rollback` | No further attempt allowed | `______` |

### Roles in the room

| Role | Responsibility | Presence |
|------|----------------|----------|
| Change manager | Keeps the times, records the gates, authorizes deviations and rollback | The whole window |
| PAM engineer (lead) | Runs the procedures on the Vault | The whole window |
| PAM engineer (second) | Double reading, runs the components, collects evidence | The whole window |
| Security architect | Watches over hardening, keys and gate G7 | G0, G1, G7 and on call |
| Windows and Linux administrator | Support on the OS, IIS, RDS, snapshots | On call |
| SOC and NOC | Alarm handling, anomaly monitoring | The whole window |
| Service owner | Decides on the functional gates and on communications | G1, G4, G8 |

> **Double reading.** Every command that stops a service, deletes files or starts an installer on the Vault is read out loud and confirmed by a second operator before it runs. It costs ten seconds and avoids the tiredness mistake at four in the morning.

### Operational freeze (from T minus 2 hours)

| Activity | State during the window |
|----------|-------------------------|
| Onboarding of accounts or safes, changes to policies and permissions | **Suspended** |
| Automatic CPM rotations | **Suspended** (services stopped) |
| New PSM sessions and credential retrieval | **Not available** while the Vault is down |
| Emergency (break-glass) access | **Available**, with its own procedure and tracking |

> **Warning: the runbook paradox.** The credentials to reach the servers during the upgrade cannot live only inside the system you are switching off. A sealed envelope prepared in advance, and **an offline copy of this document**.

## 2. Gate G0, pre-flight

| # | Activity | Time | OK |
|---|----------|------|-----|
| 1 | Opening briefing, roles confirmed, bridge open | | [ ] |
| 2 | Final health check on all nodes | | [ ] |
| 3 | Master CD and Operator CD in the room, custody register signed | | [ ] |
| 4 | Server credentials reachable without PAM (sealed envelope) | | [ ] |
| 5 | Packages on the servers, SHA-256 hashes verified on the spot | | [ ] |
| 6 | Alarm suppression turned on with the NOC and SOC, **with an expiry time** | | [ ] |
| 7 | Start-of-window communication sent | | [ ] |
| 8 | Full Vault backup started | | [ ] |
| 9 | Backup completed and renamed `Full backup prior to upgrade` | | [ ] |
| 10 | CPM services stopped on **all** instances | | [ ] |
| 11 | Disaster Recovery services stopped on **all** DR Vaults | | [ ] |
| 12 | Services on the Primary Vault stopped in a controlled order | | [ ] |
| 13 | VM snapshots of all nodes, IDs recorded in the table below | | [ ] |

### Order for stopping the services on the Primary Vault

1. `Cyber-Ark Event Notification Engine`
2. The logic container service
3. `PrivateArk Server`
4. `PrivateArk Database`
5. `PrivateArk Remote Control Agent` (if running)

These are the services the official upgrade page lists. The display names carry the CyberArk or the Idira brand depending on the release, and the installer itself lists any service still running and waits for you to stop it.

```powershell
# Survey of the CyberArk services on the current node
Get-Service | Where-Object { $_.DisplayName -like "*CyberArk*" -or $_.DisplayName -like "*PrivateArk*" } |
    Select-Object Status, StartType, DisplayName | Sort-Object DisplayName | Format-Table -AutoSize
```

### Snapshot register

| Server | Snapshot ID | Time | Verified |
|--------|-------------|------|----------|
| Primary Vault | | | [ ] |
| Passive Vault | | | [ ] |
| DR Vault, site B | | | [ ] |
| DR Vault, site C | | | [ ] |
| PVWA #1 / #2 | | | [ ] |
| CPM #1 / #2 | | | [ ] |
| PSM #1 / #2 | | | [ ] |

**Gate G0. Time: `______`. Go / No-go: `________`. Signature: `____________`**

> **Warning.** A single red criterion means postponement. You do not enter an upgrade window with known defects open.

## 3. Primary Vault

```mermaid
flowchart TD
    A["Immediate checks"] --> B["Temporary DE-HARDENING<br/>note the start time"]
    B --> C["Setup.exe in upgrade mode"]
    C --> D{"Installation<br/>without errors?"}
    D -- "No" --> R["ROLLBACK<br/>restore the snapshot"]
    D -- "Yes" --> E["Cumulative patch<br/>if planned"]
    E --> F["RE-HARDENING<br/>note the end time"]
    F --> G["Reboot the server"]
    G --> H{"Logon OK and<br/>safes readable?"}
    H -- "No" --> R
    H -- "Yes" --> I["GATE G1"]

    style B stroke:#c0392b,stroke-width:3px
    style F stroke:#1e8449,stroke-width:3px
    style R stroke:#922b21,stroke-width:2px
```

> **Warning: the de-hardening window.** Between steps B and F the server is in its least protected configuration. Time it and keep it as short as possible. Re-hardening is not something "to do later": it is part of the procedure.

### Procedure

| # | Activity | Expected check | Time | OK |
|---|----------|----------------|------|-----|
| 1 | Access from a PAW with a local administrative account | Access succeeds | | [ ] |
| 2 | Free space on all volumes | 30% or more | | [ ] |
| 3 | `ITALog.log` and Event Viewer | No recent critical error | | [ ] |
| 4 | HSM connectivity (if used) | Partition reachable | | [ ] |
| 5 | Starting version noted | `__________` | | [ ] |
| 6 | **De-hardening**. Start time: `______` | Script completed | | [ ] |
| 7 | Check that no additional network flow has been opened | Firewall unchanged | | [ ] |
| 8 | `Setup.exe` as administrator, Primary upgrade mode | Wizard started | | [ ] |
| 9 | Credentials and keys supplied according to the model in use | | | [ ] |
| 10 | Wait for completion (**do not interrupt**) | Completed without errors | | [ ] |
| 11 | Installation logs archived as evidence | Archived | | [ ] |
| 12 | Cumulative patch applied | Applied | | [ ] |
| 13 | **Re-hardening**. End time: `______`, duration: `____` minutes | Script completed | | [ ] |
| 14 | Reboot the server | Completed | | [ ] |

> **Warning: on patience.** Upgrading the audit tables of a large Vault can take more than an hour with no visible feedback. Watch disk and CPU activity to tell "slow" from "stuck". Interrupting the installer at that point is the most effective way to turn an upgrade into a restore from backup.

### Checks after the upgrade

| # | Check | Expected result | Time | OK |
|---|-------|-----------------|------|-----|
| 15 | CyberArk services started automatically | All `Running` | | [ ] |
| 16 | Vault version | Matches the target | | [ ] |
| 17 | Logon with the PrivateArk Client | Succeeds | | [ ] |
| 18 | Open a sample safe and read an object | Content intact | | [ ] |
| 19 | `ITALog.log` and Event Viewer | No critical error | | [ ] |
| 20 | Licence loaded | Valid | | [ ] |
| 21 | HSM connection (if used) | Working | | [ ] |
| 22 | **Safe and user counts compared with before the upgrade** | Matching | | [ ] |

```powershell
Get-Service | Where-Object { $_.DisplayName -like "*CyberArk*" -or $_.DisplayName -like "*PrivateArk*" } |
    Select-Object Status, DisplayName | Format-Table -AutoSize

Get-WinEvent -LogName Application -MaxEvents 100 |
    Where-Object { $_.LevelDisplayName -in @("Error","Critical") } |
    Select-Object TimeCreated, ProviderName, Id, Message | Format-List
```

**Gate G1. Time: `______`. Proceed / Rollback: `________`. PAM engineer: `______`. Service owner: `______`**

> **Warning: the last cheap moment to go back.** If even one criterion is red, you do not go on with the DR: you diagnose, involve support and, if it is not solved within the remaining time, run the rollback.

## 4. Active/passive cluster

| # | Activity | Expected check | Time | OK |
|---|----------|----------------|------|-----|
| 1 | Stop the **Cluster Vault Manager** | Stopped on both nodes | | [ ] |
| 2 | Take the shared storage offline in a controlled sequence | Storage offline | | [ ] |
| 3 | Upgrade the **passive node** with the same procedure as the Primary | Completed | | [ ] |
| 4 | Align the shared files between the nodes (table below) | Aligned | | [ ] |
| 5 | Bring the shared storage back online | Online | | [ ] |
| 6 | Restart the Cluster Vault Manager | Running on both | | [ ] |
| 7 | Check the state of the cluster and the quorum disk | Healthy | | [ ] |
| 8 | Check that a switchover is possible | Verified | | [ ] |

### Files that must be identical on the two nodes

The cluster's key and credential files must be the same on both nodes. Take the exact list from the cluster upgrade procedure of your release and write it here before the window.

| File | Content | Aligned |
|------|---------|---------|
| | | [ ] |
| | | [ ] |
| | | [ ] |

> **Warning: sensitive material.** The copy between the nodes goes over a controlled channel, with no intermediate stop on generic shares. Every temporary copy is securely deleted straight afterwards.

**Gate G2. Time: `______`. Outcome: `________`. Signature: `____________`**

## 5. DR Vault

```mermaid
sequenceDiagram
    autonumber
    participant OP as Operator
    participant VP as Primary Vault (15.2)
    participant DR as DR Vault (14.x)

    Note over DR: DR services already stopped since pre-flight
    OP->>DR: VM snapshot verified
    OP->>DR: Temporary de-hardening
    OP->>DR: Setup.exe, DR upgrade
    DR-->>OP: Installation completed
    OP->>DR: Re-hardening and reboot
    OP->>DR: Start the Disaster Recovery service
    DR->>VP: Replication request
    VP-->>DR: Full synchronization
    Note over DR: Wait until PADR.log shows<br/>a completed replication
    OP->>OP: GATE G3
```

| # | Activity | Expected check | Time | OK |
|---|----------|----------------|------|-----|
| 1 | VM snapshot of the DR available | ID recorded | | [ ] |
| 2 | Vault Disaster Recovery service stopped | Stopped | | [ ] |
| 3 | Temporary de-hardening | Completed | | [ ] |
| 4 | `Setup.exe`: the installer recognizes the DR installation | Right mode detected | | [ ] |
| 5 | Installation completed | No errors | | [ ] |
| 6 | Re-hardening and reboot | Completed | | [ ] |
| 7 | Start the Disaster Recovery service | Running | | [ ] |
| 8 | `PADR.log`: the service started without errors | No errors | | [ ] |
| 9 | `PADR.log`: a replication ran and completed | Present | | [ ] |
| 10 | `PAReplicate.log` | Replication succeeded, no errors | | [ ] |
| 11 | Repeat for every other DR Vault | | | [ ] |

```powershell
# Last lines of the DR service's log (adapt the path to the real installation)
$padr = "C:\Program Files (x86)\PrivateArk\PADR\Logs\PADR.log"
Get-Content $padr -Tail 60
Select-String -Path $padr -Pattern "ERROR|FATAL|PADR\d+E" | Select-Object -Last 40 | Format-List

# Last successful backup replication
Get-Content "C:\Program Files (x86)\PrivateArk\Replicate\PAReplicate.log" -Tail 60
```

> **Warning: if no replication completes.** The replication has not restarted. Typical causes: port 1858 blocked, replication credential not aligned, DNS not resolving. The PAM service keeps working, but **you have no online copy**: a condition to close before the end of hypercare, with a blocking action on the change request.

### Gate G3: three possible outcomes

This is the gate where it is easiest to slide into "let's go on and see". The three exits are defined strictly to avoid exactly that.

**PASS.** All the DR Vaults on the target version, a completed replication in each one's `PADR.log`, a clean `PAReplicate.log`, replication delay within the agreed threshold (`______`).

**CONDITIONAL PASS.** Allowed only if **all** these conditions are true together:

| Condition | Verified |
|-----------|----------|
| The Primary Vault is healthy (G1 in full PASS) | [ ] |
| The pre-upgrade backup has been **verified with a restore**, not just completed | [ ] |
| At least one valid, unexpired restore point exists | [ ] |
| The cause of the failed realignment is **identified**, not unknown | [ ] |
| The remaining time is enough for the components **and** for a possible rollback | [ ] |
| Risk acceptance filled in, with owner and expiry | [ ] |
| Approval of the **service owner** | [ ] |
| Approval of the **security architect** | [ ] |

Mandatory compensating controls: an additional backup of the Primary before going on, reinforced monitoring, formal communication to the service owner that you are operating **without an online copy**, remediation within the set expiry.

**FAIL.** One of these is enough: replication cannot be restored and the cause is unknown; the DR's state cannot be determined; no valid restore point; risk not accepted by one of the two approvers; not enough time for remediation or an orderly rollback.

**Gate G3. Time: `______`. Outcome: `PASS / CONDITIONAL PASS / FAIL`**

**PAM engineer: `______`**. If CONDITIONAL PASS, also **service owner `______`  ·  security architect `______`**

**Risk acceptance ID: `AR-___`  ·  Remediation expiry: `__________`**

> **Warning.** A CONDITIONAL PASS on G3 means operating without an online copy of the Vault. Acceptable for a few hours with a verified backup behind you; not acceptable as the state in which the window closes. If replication is not active again by the end of hypercare, the case goes up to the service owner as an open operational risk.

## 6. Satellite Vaults and utilities

### Satellite Vaults

| # | Activity | Expected check | OK |
|---|----------|----------------|-----|
| 1 | Primary Vault already upgraded | Confirmed | [ ] |
| 2 | Upgrade each satellite with the same procedure | Completed | [ ] |
| 3 | Configuration as a satellite (`CAVaultManager ConfigureAsSatellite`) according to the documentation of the target version | Applied | [ ] |
| 4 | Full synchronization with the Primary | Aligned | [ ] |
| 5 | Distributed queues with no messages in error | Clean | [ ] |

> **Note.** The syntax and parameters of `CAVaultManager ConfigureAsSatellite` change between releases. Do not reuse commands taken from runbooks of earlier versions without checking them. See [Satellite Vaults](03-satellite-vaults.md).

### Vault utilities

All on the **same version as the Vault**, with the latest patch available.

| Utility | Where it is installed | Upgraded | Verified |
|---------|-----------------------|----------|----------|
| PrivateArk Client | Administrative jump server; see [PrivateArk Client](13-privateark-client.md) | [ ] | [ ] |
| PACLI | Automation and script servers | [ ] | [ ] |
| CAVaultManager | Vault server | [ ] | [ ] |
| Vault Backup Utility (PAReplicate) | Backup server; see [Vault utilities](12-vault-utilities.md) | [ ] | [ ] |
| EVD (Export Vault Data) | Reporting server | [ ] | [ ] |
| Remote Control Agent and PARClient | Vault server | [ ] | [ ] |
| Cluster Vault Manager | Cluster nodes | [ ] | [ ] |

## 7. PVWA

With two or more instances behind a load balancer, upgrade **one at a time**, keeping the service available.

> **Warning: one at a time, always.** Upgrading both instances in parallel saves twenty minutes and takes away the one thing that makes this phase safe: a working node on the previous version.

### For each instance

| # | Activity | Expected check | OK |
|---|----------|----------------|-----|
| 1 | Drain from the load balancer (do not kill) | No active session | [ ] |
| 2 | Traffic served by the other instances | Service working | [ ] |
| 3 | VM snapshot | Recorded | [ ] |
| 4 | Backup of `web.config`, customizations, authentication configuration, certificates | Saved | [ ] |
| 5 | IIS and .NET prerequisites of the target version checked | Compliant | [ ] |
| 6 | Stop the IIS site | Stopped | [ ] |
| 7 | Installation in upgrade mode | Completed | [ ] |
| 8 | Cumulative patch applied | Applied | [ ] |
| 9 | **PVWA hardening script run** | Completed | [ ] |
| 10 | Customizations reapplied if overwritten | Reapplied | [ ] |
| 11 | Restart IIS | Completed | [ ] |

### Local test (pointing at the instance, not at the load balancer)

| # | Check | Expected result | OK |
|---|-------|-----------------|-----|
| 12 | Logon page reachable, right certificate | Valid | [ ] |
| 13 | Logon with a local CyberArk account | Succeeds | [ ] |
| 14 | Logon with LDAP or Active Directory | Succeeds | [ ] |
| 15 | Logon with SAML or OIDC | Succeeds | [ ] |
| 16 | Logon with PKI or smart card (if used) | Succeeds | [ ] |
| 17 | Logon with RADIUS or MFA (if used) | Succeeds | [ ] |
| 18 | *System Health*: all components visible | Visible | [ ] |
| 19 | Account search and credential retrieval (show, copy) | Succeed | [ ] |
| 20 | Graphic customizations present | Present | [ ] |
| 21 | Back into the load balancer's pool | Back in and healthy | [ ] |

```powershell
Import-Module WebAdministration
Get-Website | Select-Object Name, State, PhysicalPath | Format-Table -AutoSize
Get-ChildItem IIS:\AppPools | Select-Object Name, State | Format-Table -AutoSize
```

**Gate G4. Time: `______`. Outcome: `________`. Signature: `____________`**

## 8. CPM

```mermaid
flowchart LR
    A["Copy the CPM folder<br/>from the package and extract it"] --> B["InstallationAutomation\\Installation\\<br/>InstallationConfig.xml"]
    B --> C["Set isUpgrade = True"]
    C --> D["Check the other parameters:<br/>paths, organization data,<br/>validatePVWASecureConnect"]
    D --> E["Run CPMInstallation.ps1<br/>as administrator"]
    E --> F["CPM hardening<br/>and service restart"]

    style C stroke:#2471a3,stroke-width:2px
```

| # | Activity | Expected check | OK |
|---|----------|----------------|-----|
| 1 | PVWA already upgraded and working | G4 passed | [ ] |
| 2 | `$PSVersionTable.PSVersion` on the CPM server | 5.0 or later | [ ] |
| 3 | PVWA's TLS chain valid **from this server** | Valid | [ ] |
| 4 | VM snapshot | Recorded | [ ] |
| 5 | Backup of the installation, custom plugins, customized platforms, credential file | Saved | [ ] |
| 6 | Number of accounts queued and in error noted **beforehand** | `______` | [ ] |
| 7 | `isUpgrade` set to `True` in `InstallationConfig.xml` | Set | [ ] |
| 8 | `CPMInstallation.ps1` run as administrator | Completed | [ ] |
| 9 | Cumulative patch applied | Applied | [ ] |
| 10 | **CPM hardening script run** | Completed | [ ] |
| 11 | Custom plugins restored if needed | Restored | [ ] |
| 12 | CPM services restarted | Running | [ ] |
| 13 | CPM visible in System Health with the target version | Correct | [ ] |

> **Note.** The official upgrade procedure also runs the registration step after the installation: set `isUpgrade` to `True` in `Registration\CPMRegisterComponentConfig.xml` too, then run `CPMRegisterComponent.ps1` as administrator.

> **Note.** If the environment uses Connector Management, the CPM upgrade follows the path that platform prescribes: read *Upgrade CPM with Connector Management* for the target version.

### Bringing rotations back gradually

Releasing in one go a queue that built up during the window can trigger hundreds of simultaneous rotations. Better to find a problem on twenty accounts than on two thousand.

| # | Check | Expected result | OK |
|---|-------|-----------------|-----|
| 14 | Test rotation: Windows platform | Succeeds | [ ] |
| 15 | Test rotation: Unix or Linux | Succeeds | [ ] |
| 16 | Test rotation: database | Succeeds | [ ] |
| 17 | Test rotation: network device | Succeeds | [ ] |
| 18 | Test rotation: cloud (if used) | Succeeds | [ ] |
| 19 | **At least one custom plugin** | Working | [ ] |
| 20 | *Verify* and *reconcile* | Succeed | [ ] |
| 21 | Release of a small group (10 to 20 accounts) | Positive outcome | [ ] |
| 22 | Full release of the queue | Released | [ ] |
| 23 | Monitoring during the first hour | No mass errors | [ ] |

**Gate G5. Time: `______`. Outcome: `________`. Signature: `____________`**

## 9. PSM, PSM web apps and PSMP

### PSM, for each instance

| # | Activity | Expected check | OK |
|---|----------|----------------|-----|
| 1 | Healthy RDS role, valid CAL licences | Valid | [ ] |
| 2 | Drain from the pool or load balancer, sessions closed in a controlled way | No session | [ ] |
| 3 | VM snapshot | Recorded | [ ] |
| 4 | **Extended backup** (table below) | Completed | [ ] |
| 5 | **Empty `C:\Program Files (x86)\CyberArk\PSM\Logs\Components`** | Emptied | [ ] |
| 6 | Stop the PSM services | Stopped | [ ] |
| 7 | `Setup.exe` as administrator, or `PSMSilentInstallation.exe` with `InstallationConfig.xml` | Completed | [ ] |
| 8 | Cumulative patch applied | Applied | [ ] |
| 9 | **`PSMHardening.ps1`** run | Completed | [ ] |
| 10 | **`PSMConfigureAppLocker.ps1`** run | Completed | [ ] |
| 11 | Scripts run again with the right parameters if you use custom account names or SAML | Run | [ ] |
| 12 | Reboot the server | Completed | [ ] |

### Extended PSM backup: none of this is optional

| Item | Method | Saved |
|------|--------|-------|
| PSM installation folder | Copy | [ ] |
| Custom connection components | Copy, plus the definitions in PVWA | [ ] |
| Universal Connector packages | Copy | [ ] |
| Certificates with private keys | PFX export | [ ] |
| **GPOs applied to PSM** | `gpresult /H`, plus a backup from GPMC | [ ] |
| **AppLocker configuration** | XML export | [ ] |
| Relevant registry keys | `.reg` export | [ ] |
| Custom PowerShell scripts | Copy | [ ] |
| Session recording configuration | Documented | [ ] |

```powershell
# Before the upgrade
Get-AppLockerPolicy -Effective -Xml | Out-File "D:\Backup-PSM\AppLocker-pre-upgrade.xml" -Encoding UTF8
gpresult /H "D:\Backup-PSM\gpresult-pre-upgrade.html" /F
Remove-Item "C:\Program Files (x86)\CyberArk\PSM\Logs\Components\*" -Recurse -Force -ErrorAction SilentlyContinue

# After the upgrade: compare the AppLocker rules
Get-AppLockerPolicy -Effective -Xml | Out-File "D:\Backup-PSM\AppLocker-post-upgrade.xml" -Encoding UTF8
Compare-Object (Get-Content "D:\Backup-PSM\AppLocker-pre-upgrade.xml") `
               (Get-Content "D:\Backup-PSM\AppLocker-post-upgrade.xml")
```

> **Warning: AppLocker.** During the upgrade the custom rules are merged with the updated baseline. **Check the result of the merge anyway**: a custom connector blocked by AppLocker shows up as "the session opens and closes at once", a symptom that sends you the wrong way.

### PSM tests

| # | Check | Expected result | OK |
|---|-------|-----------------|-----|
| 13 | RDP session to a Windows server | Started and recorded | [ ] |
| 14 | Session to a Linux server | Started and recorded | [ ] |
| 15 | Session to a database | Started and recorded | [ ] |
| 16 | Session to a web application (see [PSM web apps](06b-psm-web-apps.md)) | Started and recorded | [ ] |
| 17 | **Chrome or Edge WebDriver aligned** with the installed browsers | Aligned | [ ] |
| 18 | Every custom connection component | Starts correctly | [ ] |
| 19 | Recordings created and **uploaded to the Vault** | Present in the safe | [ ] |
| 20 | Playback of a recording | Plays | [ ] |
| 21 | Ticketing integration (if used) | Working | [ ] |
| 22 | Back into the pool | Back in | [ ] |

### PSMP

| # | Activity | Expected check | OK |
|---|----------|----------------|-----|
| 23 | Backup of `/etc/ssh/sshd_config`, PSMP configuration, LDAP and sudo integration | Saved | [ ] |
| 24 | System packages and dependencies updated | Updated | [ ] |
| 25 | PSMP services stopped, package of the target version installed | Installed | [ ] |
| 26 | Configuration preserved, customizations reapplied | Verified | [ ] |
| 27 | SSH session to a Linux host | Succeeds and is recorded | [ ] |
| 28 | Session to a network device | Succeeds and is recorded | [ ] |
| 29 | LDAP authentication and user mapping | Correct | [ ] |

```bash
tar czf /root/psmp-backup-pre-upgrade.tgz /etc/ssh/sshd_config /opt/CARKpsmp/ 2>/dev/null
sha256sum /root/psmp-backup-pre-upgrade.tgz

systemctl status psmpsrv --no-pager
journalctl -u psmpsrv --since "1 hour ago" --no-pager | tail -n 50
```

**Gate G6. Time: `______`. Outcome: `________`. Signature: `____________`**

## 10. HTML5 Gateway and PTA

### HTML5 Gateway

| # | Activity | Expected check | OK |
|---|----------|----------------|-----|
| 1 | CA certificates in the OpenSSL directory, correct symlinks | Correct | [ ] |
| 2 | Backup of the Tomcat and gateway configuration | Saved | [ ] |
| 3 | Tomcat stopped, RPM package of the target version installed | Installed | [ ] |
| 4 | **Java 21** installed and set as the default runtime | Set | [ ] |
| 5 | Tomcat restarted | Running | [ ] |
| 6 | PSM session started **from a browser** and recorded | Succeeds | [ ] |

```bash
java -version
alternatives --display java
systemctl status tomcat --no-pager
tail -n 100 /var/log/tomcat/catalina.out
```

> **Warning: Java.** A gateway still pointing at an earlier version starts, but can fail in ways that are hard to diagnose (TLS handshake, sessions that do not open). Check explicitly which runtime is active.

### PTA

It is upgraded **last**, when the rest of the environment is stable: it consumes events from all the other components.

| # | Activity | Expected check | OK |
|---|----------|----------------|-----|
| 7 | Compatibility of the PTA version with the target Vault checked | Compatible | [ ] |
| 8 | Backup of the configuration, detection rules and SIEM integrations | Saved | [ ] |
| 9 | Upgrade run according to the procedure of the target version | Completed | [ ] |
| 10 | Events received from the Vault | Events arriving | [ ] |
| 11 | Events received from PSM and CPM | Events arriving | [ ] |
| 12 | Custom detection rules preserved | Present | [ ] |
| 13 | SIEM integration | Working | [ ] |
| 14 | Test event generated and detected | Detected | [ ] |
| 15 | PTA's TLS certificate valid; see [PTA TLS certificate](08a-pta-tls-certificate.md) | Valid | [ ] |

> **Behavioural baseline.** After an upgrade PTA can take some time to rebuild its profile of what is normal, and raise false positives at first. Agree a documented tolerance window with the SOC (3 to 7 days), **without turning the rules off**: you annotate them, you do not switch them off.

## 11. Gate G7, security

> **Warning: a blocking gate.** An upgrade that works perfectly but has not had its hardening reapplied is a failed upgrade. If this gate is red, the window does not close and the service is not reopened to users.

### De-hardening window

| Component | Opened at | Closed at | Duration | Within the plan |
|-----------|-----------|-----------|----------|-----------------|
| Primary Vault | | | | [ ] |
| Passive Vault | | | | [ ] |
| DR Vault, site B | | | | [ ] |
| DR Vault, site C | | | | [ ] |

### Controls

| # | Control | Expected result | OK |
|---|---------|-----------------|-----|
| 1 | Hardening reapplied on **all** components | Completed | [ ] |
| 2 | Before/after comparison run, all differences classified | Run | [ ] |
| 3 | Unneeded Windows services disabled again on the Vaults | Compliant | [ ] |
| 4 | Windows Update disabled on the Vaults according to policy | Disabled | [ ] |
| 5 | Administrative shares removed on the Vaults | Absent | [ ] |
| 6 | Antivirus or EDR active with the right exclusions; see [Defender hardening](09-defender-hardening.md) | Active | [ ] |
| 7 | Only TLS 1.2 and 1.3 enabled, weak ciphers disabled | Compliant | [ ] |
| 8 | HTTP security headers present on PVWA | Present | [ ] |
| 9 | `validatePVWASecureConnect` **not** turned off to get around a certificate | `true` | [ ] |
| 10 | AppLocker in **enforcement**, not audit-only | Enforcement | [ ] |
| 11 | Custom AppLocker rules present after the merge | Present | [ ] |
| 12 | **PSM session breakout test** passed | Passed | [ ] |
| 13 | No installation package left on the servers | Removed | [ ] |
| 14 | No copy of keys, credential files or backups on local disks | Deleted | [ ] |

> **Breakout test.** The operator actively tries to "get out" of the PSM session: open a shell, call up File Explorer, use operating-system shortcuts. If it works, the hardening has not been reapplied correctly.

### Audit continuity

| # | Control | Expected result | OK |
|---|---------|-----------------|-----|
| 15 | Vault and components send events to the SIEM | Flow active | [ ] |
| 16 | **Event format compared with a pre-upgrade sample** | Compatible | [ ] |
| 17 | Test correlation rule verified | Fired | [ ] |
| 18 | Event volume comparable with the previous period | No unexplained drop | [ ] |
| 19 | Session recordings created and kept according to retention | Compliant | [ ] |
| 20 | If the DR was used: **failback done**, or the audit gap formally documented | Done | [ ] |

### Hygiene

| # | Activity | OK |
|---|----------|-----|
| 21 | Master CD and Operator CD returned to the safe, register signed | [ ] |
| 22 | **Emergency credentials used: all rotated** | [ ] |
| 23 | Local administrative credentials used by the operators: rotated | [ ] |
| 24 | Temporary access granted for the window: revoked | [ ] |
| 25 | Alarm suppression closed with the NOC and SOC | [ ] |
| 26 | The operators' session recordings archived as evidence | [ ] |

**Gate G7. Time: `______`. APPROVED / BLOCKED: `________`. Security architect: `____________`**

## 12. Gate G8, validation and closure

| # | Activity | Time | OK |
|---|----------|------|-----|
| 1 | Level 1 validation (technical health) complete | | [ ] |
| 2 | Level 2 validation (core functions) complete | | [ ] |
| 3 | Level 3 validation on all the platform categories in use | | [ ] |
| 4 | Level 4 validation: SIEM and IdP green | | [ ] |
| 5 | Post-upgrade backup started | | [ ] |
| 6 | DR replication active and aligned | | [ ] |
| 7 | CPM services back on, queue released | | [ ] |
| 8 | Service-restored communication sent | | [ ] |
| 9 | Evidence collected and attached to the change request | | [ ] |
| 10 | Hypercare watch started | | [ ] |

### Hypercare plan

| Day | Activity |
|-----|----------|
| **D+0** | Active watch for 4 hours after reopening; a dedicated channel for reports |
| **D+1** | Check the first full run of the nightly rotations, of the nightly backup and of the DR replication |
| **D+2** | Check the audit reports; compare the SIEM event volume with the previous week |
| **D+3** | Feedback from the pilot users; check the errors accumulated in the CPM queue |
| **D+5** | DR failover test (if planned); review of the PTA false positives |
| **D+7** | Remove the VM snapshots if everything is stable; close the change request with the evidence |
| **D+30** | Retrospective; update this runbook with the lessons learned |

**Gate G8. Time: `______`. Service reopened: `Yes / No`. Service owner: `____________`**

## 13. Rollback

### Scenario A: restore from VM snapshot

**When:** the Vault upgrade fails, the service does not start, the snapshot is available. **RTO:** 20 to 40 minutes per node.

| # | Activity | Time | OK |
|---|----------|------|-----|
| 1 | Formal decision recorded (who, when, why) | | [ ] |
| 2 | Communication that the outage is extended | | [ ] |
| 3 | Check that the DR services are **still stopped** | | [ ] |
| 4 | Stop all the services on the Primary Vault | | [ ] |
| 5 | Restore the Primary's snapshot (ID: `______`) | | [ ] |
| 6 | Restore the snapshots of the passive node and the DR **if already upgraded** | | [ ] |
| 7 | Start the services, check that the version is the **previous** one | | [ ] |
| 8 | Logon with the PrivateArk Client and check a sample safe | | [ ] |
| 9 | Restore the snapshots of the components already upgraded | | [ ] |
| 10 | Restart the DR services, check in `PADR.log` that a replication completes | | [ ] |
| 11 | Restart the CPM services | | [ ] |
| 12 | Level 1 and 2 validation | | [ ] |
| 13 | Reapply and **verify** the hardening | | [ ] |
| 14 | Service-restored communication, and open the post-mortem | | [ ] |

> **Warning: consistency between nodes.** If the Primary goes back to 14.x, all the nodes already upgraded must go back too.

### Scenario B: failover to the DR

**When:** the Primary cannot be recovered in a useful time and the DR is still on 14.x and aligned. **RTO:** 15 to 30 minutes.

| # | Activity | Time | OK |
|---|----------|------|-----|
| 1 | Formal authorization of the service owner | | [ ] |
| 2 | DR aligned and on the previous version | | [ ] |
| 3 | Failover procedure run; see [DR Vault](02-vault-dr.md) | | [ ] |
| 4 | Components reach the DR (they must be registered against the DR) | | [ ] |
| 5 | Level 1 and 2 validation | | [ ] |
| 6 | **Opening of the audit gap formally recorded** | | [ ] |
| 7 | Severity 1 incident opened | | [ ] |
| 8 | **Failback planned**: it is mandatory, not optional | | [ ] |

### Scenario C: restore from full backup

**When:** no valid snapshot and no usable DR. **RTO:** 1 to 3 hours or more.

| # | Activity | Time | OK |
|---|----------|------|-----|
| 1 | Incident management activated (severity 1), CISO informed | | [ ] |
| 2 | Vendor support engaged in escalation | | [ ] |
| 3 | Backup `Full backup prior to upgrade` identified | | [ ] |
| 4 | Recovery keys retrieved from the safe (dual custody) | | [ ] |
| 5 | Restore run according to the procedure of the version in use | | [ ] |
| 6 | Vault started, integrity checked on safes of several business units | | [ ] |
| 7 | DR replication rebuilt | | [ ] |
| 8 | Components restored from snapshot | | [ ] |
| 9 | Full validation, hardening verified | | [ ] |
| 10 | **Rotation of all the credentials touched** during the incident | | [ ] |
| 11 | Formal post-mortem within 5 days | | [ ] |

### Rollback matrix: fill it in **at T-14**, not in the window

Checking compatibility *after* restoring a component means finding out at four in the morning that you cannot put it back in service, with no alternative ready.

| Component | Is rollback to 14.x with Vault 15.2 supported? | Maximum duration | Can it go back into the pool? | Alternative if not supported |
|-----------|------------------------------------------------|------------------|-------------------------------|------------------------------|
| PVWA | | | | Instance out of the load balancer, service on the others |
| CPM | | | | Rotations suspended until resolved |
| PSM | | | | Instance out of the pool, sessions on the healthy nodes |
| PSM for SSH | | | | SSH access suspended, or on another node |
| HTML5 Gateway | | | | Sessions only through the native RDP client |
| PTA | | | | Detection suspended, reinforced SIEM monitoring |

Source: the official compatibility matrix; see [section 2 of the guide](14-upgrade.md#2-the-golden-rule-version-alignment).

> **Warning.** An empty cell means the rollback of that component is not a planned option. Only forward remediation is left, and you need to know that **before** entering the window.

### Rollback of a single component

| # | Activity | OK |
|---|----------|-----|
| 1 | Remove the instance from the load balancer or pool | [ ] |
| 2 | Check that the other instances are carrying the service | [ ] |
| 3 | Restore the VM snapshot and check the previous version | [ ] |
| 4 | **Check in the compatibility matrix** that this version is supported with the Vault already upgraded | [ ] |
| 5 | If supported: put it back into the pool and plan a new attempt | [ ] |
| 6 | If not supported: keep the instance out of service until resolved | [ ] |

### Escalation to the vendor

Prepare **before** calling: contract number and preventive case, exact versions, topology, timeline of the actions with times, relevant logs, the full error message, what has already been tried, impact and remaining time.

> **Warning: the rule on time.** If the window is about to close and the case is not solved, run the rollback; the analysis goes on **outside the window**, with the service restored.

## 14. Record of the window

| Field | Value |
|-------|-------|
| Change request | |
| Authorized window | |
| Actual start and end | |
| Starting version, final version | |
| Participants (role) | |

### Gate register

| Gate | Time | Outcome | Decision maker | Notes |
|------|------|---------|----------------|-------|
| G0 Pre-flight | | | | |
| G1 Vault | | | | |
| G2 Cluster | | | | |
| G3 DR | | | | |
| G4 PVWA | | | | |
| G5 CPM | | | | |
| G6 Sessions | | | | |
| G7 Security | | | | |
| G8 Validation | | | | |

### Deviations from the runbook

Deviations come up during the window. Some are normal; others are a change of scope in disguise. The classification tells you **who can authorize what**, without debating it in the room.

| Class | Example | Who authorizes | New change request |
|-------|---------|----------------|--------------------|
| **D1, editorial** | A different log path; a slightly different service name | PAM engineer | No |
| **D2, minor operational** | Two independent steps swapped; an equivalent tool; a longer wait | Change manager | No |
| **D3, significant technical** | A verification step skipped; a different parameter; an alternative procedure from vendor support | PAM lead, security architect and service owner | No |
| **D4, change of scope** | A component that was not planned; upgrading a Credential Provider "while we are at it"; turning FIPS on | **Nobody, in the window** | Yes |
| **D5, security, keys, hardening, rollback** | Skipping the re-hardening; turning off `validatePVWASecureConnect`; copying the Master CD to disk; going on past `T_rollback` | **Nobody**: immediate stop | Yes |

| # | Time | Class | Description | Reason | Authorized by | Outcome |
|---|------|-------|-------------|--------|---------------|---------|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |

> **Warning.** D4 and D5 have no approval path in the window, by design. They are the two categories that turn a controlled change into an incident. If pressure to authorize one appears, that pressure is the signal to stop.

### Problems met

| # | Time | Component | Symptom | Cause | Remedy | Time lost |
|---|------|-----------|---------|-------|--------|-----------|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |

### Real times measured

Record them to calibrate the next windows.

| Activity | Estimate | Real | Delta |
|----------|----------|------|-------|
| Full Vault backup | 45 min | | |
| VM snapshots | 30 min | | |
| Primary Vault upgrade | 60 min | | |
| Passive node upgrade | 45 min | | |
| DR Vault upgrade | 60 min | | |
| PVWA upgrade (per instance) | 40 min | | |
| CPM upgrade (per instance) | 45 min | | |
| PSM upgrade (per instance) | 45 min | | |
| PSMP upgrade | 30 min | | |
| HTML5 Gateway upgrade | 30 min | | |
| PTA upgrade | 40 min | | |
| Re-hardening and verification | 40 min | | |
| Functional validation | 60 min | | |
| **Whole window** | **8 h** | | |

**Final outcome: `Success` / `Success with reservations` / `Rollback`**

**Change manager's signature: `____________`  Security architect's signature: `____________`**

## Checklist

- [ ] Gate G0 passed and signed
- [ ] Primary Vault, cluster and DR upgraded, replication active
- [ ] Satellite Vaults and **all** the utilities aligned with the Vault's version
- [ ] PVWA instances upgraded one at a time, all authentication methods verified
- [ ] CPM upgraded, rotations brought back gradually
- [ ] PSM, PSM web apps, PSMP and HTML5 Gateway upgraded, sessions and recordings verified
- [ ] PTA upgraded, events and detection working
- [ ] Gate G7 approved by the security architect
- [ ] Gate G8 approved by the service owner, service reopened
- [ ] Post-upgrade backup completed
- [ ] Record filled in, evidence attached to the change request
- [ ] Real times recorded for the next window

## Official references

- [Upgrade preparations](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/upgradepreparations.htm)
- [Upgrade a Primary Vault](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/upgrading-the-cyberark-vault-server.htm)
- [Upgrade between major versions](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/upgrading-the-cyberark-vault-server-passive-between-versions.htm)
- [Upgrade PVWA](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/pvwa-upgrade.htm)
- [Upgrade CPM](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/cpm-upgrade.htm)
- [Upgrade CPM with Connector Management](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/cpm_cm_upgrade.htm)
- [Vault, PVWA and component version compatibility](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20sysreq/compatibility_component_versions.htm)

*Record every deviation from this runbook: it is the information that makes the next window reliable. A runbook that comes out of a change identical to how it went in has not really been used.*
