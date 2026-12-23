# Upgrading PAM 14.x to 15.2

[Back to the README](../README.md)

How to upgrade a CyberArk PAM Self-Hosted environment from the 14.x series to 15.2: the order of the components, the prerequisites, the restore points and the rollback criteria. The step-by-step execution is in the [runbook](14a-upgrade-runbook.md).

## Contents

1. [What changes in 15.2](#1-what-changes-in-152)
2. [The golden rule: version alignment](#2-the-golden-rule-version-alignment)
3. [Upgrade order](#3-upgrade-order)
4. [Prerequisites and preliminary checks](#4-prerequisites-and-preliminary-checks)
5. [Firewall flows required](#5-firewall-flows-required)
6. [Backups and restore points](#6-backups-and-restore-points)
7. [Strategy: try it on the DR first](#7-strategy-try-it-on-the-dr-first)
8. [Decision gates](#8-decision-gates)
9. [Rollback](#9-rollback)
10. [After the upgrade](#10-after-the-upgrade)
11. [Troubleshooting](#11-troubleshooting)

## 1. What changes in 15.2

15.2 was the latest GA release when this chapter was written. The changes that directly affect an upgrade from 14.x:

| Change | Effect on the upgrade |
|--------|-----------------------|
| **Windows Server 2025** supported on all components (Vault, CPM, PSM, PVWA) | None in this window: it allows a later OS refresh as a separate change |
| **FIPS 140-3 compatibility** | To be assessed separately: do **not** turn FIPS mode on in the same window as the upgrade |
| `validatePVWASecureConnect` **on by default** since 15.0 | CPM validates PVWA's TLS certificate during installation: an invalid chain blocks the installation |
| **Silent PSM installation** (`PSMSilentInstallation.exe`) | A chance to standardize the deployment across all PSM servers |
| **Pure IPv6** support (since 14.4, now consolidated) | Nothing to do if you stay on IPv4 |
| Rebranding to **Idira, by Palo Alto Networks** | Logos and names change in the documentation and in the UI |

> **Warning.** `validatePVWASecureConnect` is the silent requirement that makes the most change windows fail. If PVWA shows a self-signed certificate today, or one with an incomplete chain, fix it **first**, in a separate change. The check is in [section 4](#4-prerequisites-and-preliminary-checks).

> **Note.** The exact number of the target release, the supported upgrade path and the system requirements must be read again in the official documentation listed at the end of this page on the day of the freeze. This guide defines the method; the official documentation defines the values.

## 2. The golden rule: version alignment

The [official compatibility matrix](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20sysreq/compatibility_component_versions.htm) does **not** require every component to be on the same version: components are compatible with each other during their respective development life (for example Vault 14.4 with PVWA 14.0, CPM 14.6 with PVWA 14.2). What makes the upgrade order non-negotiable are two more precise constraints:

1. **The Vault can never be on a lower version** than the components that query it. It is upgraded first, always.
2. **CPM 15.2 requires Vault and PVWA at 15.2 or later**: for 15.2 the documentation explicitly requires the order Vault, PVWA, CPM.

And one practical rule:

3. **After the Vault, bring every utility to the Vault's version**: PrivateArk Client, PACLI, CAVaultManager, Vault Backup Utility (PAReplicate), Remote Control Agent. If there is a patch, use the latest patch. This is the step forgotten most often, and it produces errors with misleading messages.

Before starting, fill in this table from the official compatibility matrix:

| Question | Answer | Where to check |
|----------|--------|----------------|
| Exact current version (with patch level) of every component | | PVWA, System Health |
| Is the direct upgrade 14.x to 15.2 supported? | | Upgrade documentation |
| If not, which intermediate steps? | | |
| What is the latest 15.2 patch? | | Marketplace or vendor portal |
| Which components can stay on 14.x for a while? | | Compatibility matrix |
| For how long can the DR stay misaligned? | | Compatibility matrix |

## 3. Upgrade order

The order mirrors the installation order described in the [README](../README.md), with one substantial difference: **the DR is upgraded after the Primary, not together with it**.

```mermaid
flowchart TB
    A(["Pre-flight: backup, stop services, snapshot"]) --> B["1. Primary Vault"]
    B --> G1{"Gate G1<br/>Vault started,<br/>logon OK,<br/>safes readable"}
    G1 -- "fail" --> RB["Rollback<br/>see section 9"]
    G1 -- "pass" --> C["2. Passive cluster node"]
    C --> D["3. DR Vault (all sites)"]
    D --> E["4. Satellite Vaults"]
    E --> F["5. Vault utilities<br/>PrivateArk Client, PACLI,<br/>CAVaultManager, Replicate"]
    F --> H["6. PVWA (one node at a time)"]
    H --> I["7. CPM"]
    I --> J["8. PSM and PSM web apps"]
    J --> K["9. PSMP"]
    K --> L["10. HTML5 Gateway"]
    L --> M["11. PTA"]
    M --> N["12. Re-hardening and validation"]
    N --> O(["End of the window"])

    style B stroke:#c0392b,stroke-width:3px
    style G1 stroke:#c0392b,stroke-width:2px
    style D stroke:#d68910,stroke-width:2px
    style N stroke:#1e8449,stroke-width:2px
```

**Why this order:**

| Step | Reason |
|------|--------|
| Vault first | It is the only possible order: no component can be ahead of the Vault's version |
| Passive node straight after | The two cluster nodes must be aligned for the switchover to work |
| DR **after** the Primary | As long as the DR is on the previous version, a way back remains |
| Satellites after the Primary | They replicate from the Primary |
| Utilities straight after the Vault | Misaligned utilities produce errors that are hard to read |
| PVWA before CPM | Explicitly recommended by the official documentation |
| PSM after PVWA | It depends on the configuration PVWA exposes |
| HTML5 Gateway after PSM | It consumes PSM |
| PTA last | It consumes events from everything else: upgrading it earlier raises false alarms |

### The three irreversible moments

There is not **one** point of no return: there are three, and confusing them leads to wrong decisions in the room.

| # | Moment | When it happens | Cost of rolling back from there on |
|---|--------|-----------------|------------------------------------|
| **1** | **Application commit** | Primary Vault upgraded, first logon succeeded, a safe verified (G1) | Snapshot restore: 20 to 40 minutes |
| **2** | **Reduced reversibility** | First DR Vault upgraded | Full restore from backup: 1 to 3 hours. Failover is no longer a way back |
| **3** | **Operational deadline** | At the `T_rollback` time set in the change request | No further attempts: the rollback **starts** |

> **Warning.** Between 1 and 2 there is a deliberate window, the cluster and the verification, in which you can still fall back cheaply. Do not rush through it: if doubts remain about the Primary, you stop there. Gate G1 is passed with conviction, not with optimism.

## 4. Prerequisites and preliminary checks

### Checks for the whole environment (at T-14, repeated at T-1)

| Check | How | Expected result |
|-------|-----|-----------------|
| State of the components | PVWA, System Health | All green |
| Errors in the Vault's logs | `ITALog.log`, Event Viewer | No recurring error left unexplained |
| DR replication | `PADR.log` in `Program Files (x86)\PrivateArk\PADR\Logs\` | Last replication succeeded |
| Last full backup (PAReplicate) | `PAReplicate.log` in `Program Files (x86)\PrivateArk\Replicate\` | Succeeded within 24 hours |
| Disk space on all nodes | | **30% free or more** |
| Certificates about to expire | PAM certificate inventory | None within 90 days |
| NTP | On all nodes | Drift under 1 second |
| Forward and reverse DNS | Between all nodes | Correct in both directions |
| Licence | PVWA, licence | Valid, with enough capacity |
| Authentication methods | LDAP, SAML, PKI, RADIUS | A test logon succeeds for each |

> **Warning.** An environment that is not healthy today does not become healthy with an upgrade. If a check is red, fix it first or postpone the window. During the change, a defect that was already there cannot be told apart from a problem caused by the upgrade.

### Prerequisites by component

| Component | Additional prerequisites |
|-----------|--------------------------|
| **Vault** | 30% or more free on the data volume (the audit tables grow a lot from 14.x on); Visual C++ Redistributable up to date; **Master CD and Operator CD physically verified**; the Vault's Administrator password available; the servers' local passwords (the Vault is hardened, access may not go through the domain); HSM connectivity if one is used |
| **PVWA** | IIS and .NET prerequisites of the target version; **valid and complete TLS chain**; backup of `web.config` and customizations; SAML or PKI configuration exported |
| **CPM** | **PowerShell 5 or later**; PVWA's certificate verifiable *from this server*; backup of custom plugins and platforms |
| **PSM** | Healthy RDS role and **valid CAL licences**; extended backup of the installation, connection components, GPOs, **AppLocker configuration** and registry; `Logs\Components` folder emptied before starting |
| **PSM web apps** | Chrome or Edge WebDriver aligned (see [PSM web apps](06b-psm-web-apps.md)); the connectors' AppLocker rules saved |
| **PSMP** | Supported Linux distribution; backup of `sshd_config` and of the PSMP configuration |
| **HTML5 Gateway** | CA certificates in the OpenSSL directory and correct symlinks; **Java 21** available as the runtime |
| **PTA** | Version compatible with the target Vault; backup of the configuration, detection rules and SIEM integrations |

### A quick check of PVWA's TLS chain (from the CPM server)

> **Warning.** Run it from the CPM server, not from your workstation. The root CA stores can differ: a certificate trusted by your PC may not be trusted by CPM, and it is CPM that decides whether the installation starts.

```powershell
$pvwa = "pvwa.example.com"   # the FQDN the components use, not the server's hostname

$tcp = New-Object System.Net.Sockets.TcpClient($pvwa, 443)
$script:tlsErrors = [System.Net.Security.SslPolicyErrors]::None
# The callback is permissive ONLY so that an invalid certificate can still be inspected:
# the real outcome is captured and reported, never ignored.
$cb  = { param($s,$c,$ch,$e) $script:tlsErrors = $e; return $true }
$ssl = New-Object System.Net.Security.SslStream($tcp.GetStream(), $false, $cb)
$ssl.AuthenticateAsClient($pvwa)
$cert = [System.Security.Cryptography.X509Certificates.X509Certificate2]$ssl.RemoteCertificate

# 1) Host name
$nameOk = -not ($script:tlsErrors -band [System.Net.Security.SslPolicyErrors]::RemoteCertificateNameMismatch)
# 2) Validity period
$now = Get-Date
$timeOk = ($cert.NotBefore -le $now -and $now -le $cert.NotAfter)
# 3) Trust chain built with the stores of THIS host: this is the check
#    that decides how validatePVWASecureConnect behaves
$chain = New-Object System.Security.Cryptography.X509Certificates.X509Chain
$chainOk = $chain.Build($cert)

"Subject         : $($cert.Subject)"
"Issuer          : $($cert.Issuer)"
"Expires         : $($cert.NotAfter.ToString('yyyy-MM-dd')) ($([int]($cert.NotAfter - $now).TotalDays) days)"
"Protocol        : $($ssl.SslProtocol)"
"Host name OK    : $nameOk"
"Validity OK     : $timeOk"
"Chain OK        : $chainOk"
$chain.ChainStatus | Where-Object Status -ne 'NoError' |
    ForEach-Object { "  Chain: $($_.Status) - $($_.StatusInformation.Trim())" }

if ($chainOk -and $nameOk -and $timeOk) {
    Write-Host "OK: validatePVWASecureConnect will not block the installation from this host" -ForegroundColor Green
} else {
    Write-Host "BLOCKING: fix the certificate BEFORE the window" -ForegroundColor Red
}
$ssl.Dispose(); $tcp.Close()
```

> **Acceptance criterion for the test.** It must **fail** on a self-signed certificate. If it reports success, the test is broken, not the certificate. A check that opens the connection accepting any certificate *reads* the data but *validates* nothing: it shows issuer and expiry even with a broken chain.

### Getting the packages

- Download **only** from the official portal, with a personal account.
- Verify the **SHA-256 hash** and the digital signature before moving the files to the servers.
- Verify the hash again **on the destination server**.

```powershell
Get-FileHash -Algorithm SHA256 .\PAM-SelfHosted-15.2.zip | Format-List
```

## 5. Firewall flows required

The upgrade needs no new flows compared with normal operation: it needs **the existing ones, working**. A firewall that blocks 1858 between Primary and DR shows up only when the replication does not restart, which is the worst moment.

| Source | Destination | Port | Protocol | Why, and notes |
|--------|-------------|------|----------|----------------|
| Primary Vault | DR Vault, Satellites | 1858 | TCP | Replication: check **before** stopping the services and **after** upgrading the DR |
| Primary Vault | Backup server (Replicate) | 1858 | TCP | Full backup before and after the upgrade |
| PVWA, CPM, PSM, PSMP | Vault or DR Vault | 1858 | TCP | Registration and operation of the upgraded components |
| CPM | PVWA | 443 | HTTPS | Certificate validation during installation (`validatePVWASecureConnect`) |
| Administrative workstation (PAW) | PAM servers | 3389 | TCP | Running the upgrade; **only** from a PAW, never from office workstations |
| Internal package repository | PAM servers | 445 / 443 | TCP | Transfer of the verified packages |
| Vault, components | SIEM, syslog | 514 / 6514 | TCP/UDP/TLS | Audit continuity: check after the upgrade |
| Vault | HSM | per the vendor | TCP | Validate **before** stopping the Vault: a Vault that cannot reach the HSM does not start |
| Components | NTP | 123 | UDP | Clock drift means invalid SAML assertions |

No **additional** flow towards the Vault zone should be opened in the same window as the de-hardening. The two mitigations are not removed at the same time.

## 6. Backups and restore points

> **Warning.** A backup that has not been verified is not a backup. Before the window the restore must be **really tried**, on an isolated environment.

### The right sequence (the order matters)

```mermaid
sequenceDiagram
    autonumber
    participant OP as Operator
    participant VP as Primary Vault
    participant DR as DR Vault
    participant VI as Virtualization

    OP->>VP: Check health and disk space
    OP->>VP: Full backup of the Vault
    OP->>OP: Rename it "Full backup prior to upgrade"
    OP->>DR: Check that replication is aligned
    OP->>DR: STOP the DR services on ALL the DR Vaults
    OP->>VP: STOP the services in a controlled order
    Note over VP: CPM, DR, PrivateArk Server,<br/>Event Notification Engine,<br/>Logic Container
    OP->>VI: VM snapshot with services stopped (consistent)
    OP->>VP: Only now: start the upgrade
```

### What to save

| Area | Items |
|------|-------|
| **Vault** | Full backup (Replicate); VM snapshot; `DBParm.ini`, `PARagent.ini`, `Passparm.ini`, licence file |
| **Cluster** | The cluster's key and credential files, as listed in the cluster procedure of your release: sensitive material, over a controlled channel |
| **PVWA** | `web.config`, UI customizations, SAML, OIDC or PKI configuration, certificates with their private keys |
| **CPM** | Installation folder, custom plugins and platforms, credential file |
| **PSM** | Installation, connection components, Universal Connector packages, GPOs, **AppLocker (XML export)**, registry keys, custom scripts |
| **PSMP** | `/etc/ssh/sshd_config`, PSMP configuration, LDAP and sudo integration |
| **HTML5 Gateway** | Tomcat configuration, certificates, OpenSSL directory |
| **PTA** | Configuration, detection rules, integrations |
| **Metadata** | Export of the account and safe inventory, System Health screenshot before the upgrade, list of the starting versions |

> **Operational note.** Rename the backup explicitly, for example `Full backup prior to upgrade 15.2 - RFC-xxxxx`. During a rollback at three in the morning nobody should have to wonder which of the seven backups is the right one.

### Retention and destruction

> **One rule.** Backups, snapshots and configuration copies follow the **company retention policy**. The values below are the *operational minimums* this upgrade needs: if the policy says otherwise, the policy wins. The actual duration and the destruction date go in the change request.

| Item | Operational minimum | Destruction |
|------|---------------------|-------------|
| Full Vault backup before the upgrade | 90 days | Documented secure deletion |
| VM snapshots | 7 days past the end of hypercare | Removed after a positive outcome |
| Copies of application configuration | 90 days | Secure deletion |
| **Copied credential files** | **End of the window** | **Immediate** secure deletion |
| **Copied certificates with private keys** | **End of the window** | **Immediate** secure deletion |
| Evidence and logs of the window | Per the audit policy | Per policy |

> **Warning.** For material that holds secrets in clear, the minimum and the maximum are the same. Credential files and private keys are deleted at the end of the window: keeping them "just in case" means leaving copies of privileged credentials outside the Vault.

### Restore points

| Restore point | Covers | Estimated RTO | Data loss |
|---------------|--------|---------------|-----------|
| VM snapshot of the Vault | The whole state of the server | 20 to 40 minutes | None (services were stopped at the snapshot) |
| Full Vault backup | Data, safes, metadata | 1 to 3 hours | Back to the last backup |
| DR Vault not yet upgraded | A working service on the previous version | 15 to 30 minutes | Back to the last replication |
| VM snapshots of the components | A single component | 15 to 30 minutes each | None |

## 7. Strategy: try it on the DR first

The official documentation recommends **assessing the process with a preliminary upgrade on one of the DR Vaults**: it is the most effective way to check that the path is clean and to keep the Primary's downtime to a minimum.

```mermaid
flowchart LR
    A["Test environment<br/>a copy of production"] --> B["Full rehearsal<br/>T-21 days"]
    B --> C["Rehearsal on a DR Vault<br/>in production, T-7"]
    C --> D{"Clean outcome?"}
    D -- "No" --> E["Analysis, remediation,<br/>new schedule"]
    E --> B
    D -- "Yes" --> F["Change window"]
    F --> G["Hypercare, 5 to 7 days"]

    style C stroke:#d68910,stroke-width:2px
    style F stroke:#2471a3,stroke-width:2px
```

> **Note.** If after the rehearsal the DR stays on the target version while the Primary is still on 14.x, you are running a mixed configuration. Check in the compatibility matrix that it is supported; if in doubt, bring the DR back to the previous version from its snapshot after the rehearsal.

## 8. Decision gates

You do not move to the next component without passing the previous gate. Each gate has a named decision maker and is recorded with its time in the [runbook](14a-upgrade-runbook.md).

Each gate has **three outcomes**, not two. `CONDITIONAL PASS` spares the room from choosing between stopping everything and pretending nothing happened, but it requires a written risk acceptance: owner, compensating control and expiry.

| Gate | After | PASS | CONDITIONAL PASS | FAIL |
|------|-------|------|------------------|------|
| **G0** | Pre-flight | All criteria green | **Not allowed** | Window cancelled |
| **G1** | Primary Vault | Service started, logon OK, a safe readable, clean logs, consistent counts | **Not allowed** | Snapshot rollback |
| **G2** | Cluster | Nodes aligned, healthy quorum, switchover verifiable | Running on a single node, signed waiver with an expiry | Rollback |
| **G3** | DR | Replication completed and aligned, as shown in `PADR.log` | Only under the strict conditions in the [runbook](14a-upgrade-runbook.md#5-dr-vault) | Rollback or suspension |
| **G4** | PVWA | Logon with **all** the authentication methods | One secondary method failing, with a workaround communicated | Rollback of the single instance |
| **G5** | CPM | A successful rotation on every kind of platform | One kind cannot be verified, rotations of that kind suspended | Instance rollback |
| **G6** | PSM, PSMP, HTML5 | RDP, SSH and browser sessions started and recorded | One custom connector failing, instance taken out of the pool | Instance rollback |
| **G7** | **Security** | Hardening verified by comparison, audit to the SIEM working | **Not allowed** | **Blocking: the window does not close** |
| **G8** | Validation | Test matrix passed, post-upgrade backup succeeded | Level 4 incomplete, with actions tracked in hypercare | Extended hypercare or rollback |

**Who decides:**

| Gate | PASS | CONDITIONAL PASS |
|------|------|------------------|
| G0 | PAM engineer and security architect | not allowed |
| G1 | PAM engineer and service owner | not allowed |
| G2, G4, G5, G6 | PAM engineer | PAM engineer and change manager |
| G3 | PAM engineer | Service owner **and** security architect |
| G7 | Security architect | not allowed |
| G8 | Service owner | Service owner |

> **Warning.** G0, G1 and G7 allow no conditional outcome. They are the three points where going on "with reservations" means operating a tier-0 system whose state you do not know: before starting, straight after touching the Vault, and before reopening the service to users.

## 9. Rollback

```mermaid
flowchart TD
    S["Problem detected"] --> T{"Time left<br/>in the window?"}
    T -- "under 1 h" --> R0["Start the rollback<br/>with no further attempts"]
    T -- "over 1 h" --> Q1{"Only one<br/>component?"}
    Q1 -- "Yes" --> C1["Roll back the single instance<br/>from its snapshot"]
    Q1 -- "No" --> V2{"Does the Vault<br/>start?"}
    V2 -- "Yes, with anomalies" --> V3["Escalate to the vendor<br/>severity 1"]
    V2 -- "No" --> R1{"Valid VM<br/>snapshot?"}
    R1 -- "Yes" --> RB1["A: restore the snapshot<br/>RTO 20-40 min"]
    R1 -- "No" --> R2{"DR still<br/>on 14.x?"}
    R2 -- "Yes" --> RB2["B: fail over to the DR<br/>RTO 15-30 min"]
    R2 -- "No" --> RB3["C: restore from backup<br/>RTO 1-3 h"]

    style RB3 stroke:#c0392b,stroke-width:3px
    style RB2 stroke:#d68910,stroke-width:2px
    style R0 stroke:#c0392b,stroke-width:2px
```

### The deadline is a time, not a judgment

Three times are calculated **in the change request** and written on the whiteboard in the room:

| Time | How it is calculated | Example (window 22:00 to 09:00) |
|------|----------------------|---------------------------------|
| **T_end** | End of the authorized window | 09:00 |
| **T_rollback** | `T_end` minus the rollback RTO minus 30 minutes of communication | 09:00 − 3 h − 30 min = **05:30** |
| **T_alert** | `T_rollback` minus 60 minutes | **04:30** |

- At **T_alert** the change manager states the remaining time out loud, and the team assesses whether the scope can be completed.
- At **T_rollback** no further remediation attempts are allowed: the rollback is run, however close the solution seems.

> **Why a time and not an assessment.** At four in the morning, after six hours of work, the judgment "we are nearly there" is systematically optimistic. A time decided with a cool head is the only defence against that bias.

> **Warning: consistency between nodes.** If the Primary goes back to 14.x, **all** the nodes already upgraded must go back too. A DR on 15.2 with a Primary on 14.x is not a supported configuration and the replication will not work.

> **Warning: the hidden cost of failover.** After using the DR Vault, **failback is mandatory**. Without failback, password accesses are not audited: it is a break in the audit chain, not just a technical detail.

The detailed procedure for the three scenarios is in the [runbook](14a-upgrade-runbook.md#13-rollback).

## 10. After the upgrade

### Re-hardening (mandatory)

The installer changes permissions, services and registry keys. The hardening scripts bring most settings back to the baseline, but **what the installer added and the baseline does not know about stays as it is**. That is why the verification is done by comparison.

| Component | Action |
|-----------|--------|
| Vault | Script that closes the services again; check that the unneeded services are disabled again |
| PVWA | PVWA hardening script; check the security headers and the TLS protocols |
| CPM | CPM hardening script; `validatePVWASecureConnect` **not** turned off to get around a certificate |
| PSM | `PSMHardening.ps1` and `PSMConfigureAppLocker.ps1`; check the merge of the custom AppLocker rules |
| PSMP, HTML5 | SSH and Tomcat configuration compliant with the baseline |
| All | See also [Defender hardening](09-defender-hardening.md) for the EDR and antivirus exclusions |

### Verification by comparison

> **Warning.** Sorting is not cosmetic. `Get-Service` and `Get-NetFirewallRule` do not guarantee a stable order between two runs: without `Sort-Object` on the keys, `Compare-Object` produces dozens of phantom differences that bury the real ones.

```powershell
# BEFORE the upgrade, on every server
$out = "D:\Evidence\$env:COMPUTERNAME-pre"
New-Item -ItemType Directory -Force -Path $out | Out-Null
Get-Service | Select-Object Name, DisplayName, Status, StartType |
    Sort-Object Name |
    Export-Csv "$out\services.csv" -NoTypeInformation -Encoding UTF8
Get-LocalGroupMember -Group "Administrators" |
    Sort-Object Name |
    Export-Csv "$out\administrators.csv" -NoTypeInformation -Encoding UTF8
Get-NetFirewallRule | Where-Object Enabled -eq $true |
    Select-Object Name, DisplayName, Direction, Action |
    Sort-Object Name |
    Export-Csv "$out\firewall.csv" -NoTypeInformation -Encoding UTF8

# AFTER the re-hardening: the same exports into -post, then the comparison.
# Compare the CONFIGURATION (StartType), not the momentary state (Status):
# a service stopped in the middle of the window is not a hardening deviation.
$diff = Compare-Object `
    (Import-Csv "$out\services.csv" | Sort-Object Name) `
    (Import-Csv "D:\Evidence\$env:COMPUTERNAME-post\services.csv" | Sort-Object Name) `
    -Property Name, StartType -PassThru | Sort-Object Name, SideIndicator

$diff | Select-Object SideIndicator, Name, DisplayName, StartType |
    Export-Csv "D:\Evidence\$env:COMPUTERNAME-post\service-differences.csv" -NoTypeInformation -Encoding UTF8
"{0} configuration differences to classify" -f $diff.Count
```

Every difference is classified, and the classification decides whether the gate closes:

| Category | Meaning | Action | Blocks G7 |
|----------|---------|--------|-----------|
| **Expected and documented** | A change the new version brings | Note it and update the baseline | No |
| **Expected but to be fixed** | A leftover of the de-hardening | Fix it at once and check again | No, once fixed |
| **Unexpected** | Nobody can explain why it changed | It must be understood before closing the gate | **Yes** |

> **Warning.** Gate G7 does not close with "unexpected" differences still open. An unexplained change on a tier-0 system is not filed as "probably normal": either it is explained, or it is brought back to the baseline.

### Functional validation

| Level | Content | Duration |
|-------|---------|----------|
| 1, technical health | Services running, right versions, clean logs, DR replication active | 10 minutes |
| 2, core functions | Logon (all methods), credential retrieval, session, rotation, recording | 30 minutes |
| 3, coverage | One platform and one connector per category (Windows, Unix, database, network, cloud, web) | 45 minutes |
| 4, integrations | SIEM, IdP, ticketing, REST API, backup, Credential Provider | 30 minutes |
| 5, real paths | Pilot users, one per business unit | Hypercare |

> **Warning: the silent drop.** Between major versions the format of the audit events can change. Correlation rules built on the previous format can stop raising alarms **without giving any error**. Comparing the event volume with the previous period is the quickest way to notice.

### Hygiene after the window

- [ ] Master CD and Operator CD returned to the safe, register signed
- [ ] Emergency credentials used during the window: **all rotated**
- [ ] Temporary copies of credential files and certificates securely deleted
- [ ] Installation packages removed from the servers
- [ ] Alarm suppression closed with the NOC and SOC
- [ ] VM snapshots removed at the end of hypercare (not before)
- [ ] CMDB updated with the new versions

## 11. Troubleshooting

| Symptom | Likely cause | Remedy |
|---------|--------------|--------|
| The Vault installer does not start | Services still running, or hardening not removed | Check the services; run the opening script again; launch as administrator |
| Error on the Visual C++ Redistributable | Redistributable missing or incompatible | Install the version the target release requires |
| Installation stuck for over an hour | The audit tables are being upgraded on a large database | **Do not interrupt**: watch disk and CPU activity; if in doubt, contact support before acting |
| The Vault does not start after the reboot | Server key not available (medium removed, or HSM unreachable) | Check the Operator CD and the HSM connectivity |
| `PADR.log` shows no completed replication | Replication did not restart | Check port 1858, the replication credentials and DNS |
| CPM installation blocked on the certificate | `validatePVWASecureConnect` with an invalid chain | **Fix the certificate**; do not turn the validation off |
| The PSM session opens and closes at once | AppLocker blocks the connector's executable | Check the AppLocker events; compare the rules with the pre-upgrade backup |
| The HTML5 session does not open | Wrong Java runtime, or OpenSSL symlinks | `java -version`, `alternatives --display java`; check the CA certificates |
| RDS licence error on PSM | Expired CALs, or licence server unreachable | Check the RDS role: it does not block the upgrade but it prevents sessions |
| Safe or user count different from before | Incomplete migration | **Stop** and open an urgent case with support before going on |

More cases, diagnostic commands and a map of the logs are in the [runbook](14a-upgrade-runbook.md).

## Checklist

- [ ] Complete inventory of the components, including the Credential Providers on the application servers
- [ ] Upgrade path confirmed in the official documentation (direct, or in steps)
- [ ] Vault and component compatibility matrix checked
- [ ] Health check green on all nodes, defects fixed
- [ ] PVWA's TLS chain verified **from the CPM server**
- [ ] 30% or more disk space free on all volumes
- [ ] Packages downloaded from the official portal, SHA-256 hashes verified
- [ ] Upgrade rehearsal run in the test environment, times measured
- [ ] Upgrade rehearsal run on a DR Vault
- [ ] Backup restore test succeeded on an isolated environment
- [ ] Master CD and Operator CD physically verified
- [ ] Server credentials reachable **without going through PAM**
- [ ] VM snapshots planned, IDs recorded
- [ ] Runbook available offline, checklists printed
- [ ] Change approved, window communicated, on-call confirmed
- [ ] Preventive case opened with the vendor's support

## Official references

- [Release Notes / What's New](https://docs.cyberark.com/pam-self-hosted/latest/en/content/release%20notes/rn-whatsnew.htm)
- [Upgrade preparations](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/upgradepreparations.htm)
- [Upgrade between major versions](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/upgrading-the-cyberark-vault-server-passive-between-versions.htm)
- [Upgrade a Primary Vault](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/upgrading-the-cyberark-vault-server.htm)
- [Upgrade PVWA](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/pvwa-upgrade.htm)
- [Upgrade CPM](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/cpm-upgrade.htm)
- [CPM pre-upgrade tasks](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/cpm-upgrade-prereq-tasks.htm)
- [Harden PVWA and CPM with the script](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/cpm-hardening-intro.htm)
- [Vault, PVWA and component version compatibility](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20sysreq/compatibility_component_versions.htm)
- [Recommended server specifications](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20sysreq/recommended%20server%20specifications.htm)
- [End-of-life policy, self-hosted products](https://docs.cyberark.com/end-of-life-policy/latest/en/content/eol-self-hosted-products.htm)

*Upgrading PAM is a tier-0 activity: while it is down, administrative work on the whole infrastructure stops. Always check versions, upgrade paths and requirements in the official documentation of the release you actually have installed.*
