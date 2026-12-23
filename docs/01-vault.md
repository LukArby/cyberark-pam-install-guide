# Digital Vault

[Home](../README.md)

Installing the Vault, with the operational notes and the security checks.

## 1. What the Vault is

![The Digital Vault in its isolated network](images/vault.svg)

*The Digital Vault in its isolated network: internal services, inbound flows from the components (TCP/1858), replication to the DR and controlled outbound flows.*

The **Digital Vault** is the core of CyberArk PAM Self-Hosted. It stores the credentials, enforces access control and provides the base services the other components use.

### Installed services

| Windows service | What it is for |
|-----------------|----------------|
| PrivateArk Database | encrypted store of credentials and metadata |
| PrivateArk Server | the main Vault service (CyberArk protocol on TCP/1858) |
| CyberArk Logic Container | Vault application services (for example PSM recordings and metadata) |
| CyberArk Event Notification Engine (ENE) | email notifications and event handling |
| CyberArk Hardened Windows Firewall | manages the Windows firewall rules after hardening |
| Cyber-Ark Remote Control Agent | only if installed: remote control through PARClient (TCP/9022) |

The default installation path is `C:\Program Files (x86)\PrivateArk\Server`. There you find `Conf\` (DBParm.ini, Vault.ini, PARagent.ini), `Logs\` (ITALog.log, Trace.*) and `Syslog\`.

### Resources

| Resource | Minimum | Suggested |
|----------|---------|-----------|
| CPU | 4 cores | 8 or more |
| RAM | 8 GB | 16 GB or more |
| Disk | 100 GB | 500 GB or more, SSD |

Always check sizing and hardware requirements in the official documentation of the version in use.

## 2. Preparation

### 2.1 Operating system

- Windows Server 2016
- Windows Server 2019
- Windows Server 2022
- Windows Server 2025 (from version 15.2)

Check operating system support in the official documentation of the version in use.

### 2.2 Prerequisites

1. **.NET Framework 4.8 Runtime.** Install it and reboot when asked.
2. **Microsoft Visual C++ Redistributable 2015-2022 (x86 and x64).** Install the packages and reboot if asked.
3. **Network isolation (workgroup).** The Vault server must **never** be joined to an Active Directory domain. It belongs to an isolated workgroup.
4. **No antivirus or third-party software.** Do not install unauthorized software on the Vault. Any security, backup or monitoring agent must be approved and checked against the official documentation of the version in use.
5. **Time synchronization (NTP).** The Vault synchronizes with an authorized corporate NTP server. Wrong time affects connections, audit and replication.

### 2.3 Preparing the files

```powershell
# Staging folder
New-Item -ItemType Directory -Path C:\CyberArk\Install -Force
# Copy the files of the authorized installation package into it,
# then go to the Server folder
```

### 2.4 Accounts

The Vault server uses **local** accounts and stays in a **workgroup**, not in an Active Directory domain.

```powershell
# Local administrative account; the password is typed, not written in the script
$username = "CyberArkAdmin"
$password = Read-Host "Temporary password, compliant with the policy" -AsSecureString
New-LocalUser -Name $username -Password $password -Description "CyberArk Administrator"
Add-LocalGroupMember -Group "Administrators" -Member $username
```

### 2.5 Network and network adapter

Configure the network adapter **before** starting the installation:

1. **Static IP.** Set by hand.
2. **No DNS registration.** IPv4 properties, *Advanced*, *DNS* tab: **clear** *Register this connection's addresses in DNS*. The Vault uses controlled name resolution, for example the `hosts` file where planned.
3. **No NetBIOS.** IPv4 properties, *Advanced*, *WINS* tab: select **Disable NetBIOS over TCP/IP** and turn off *LMHOSTS lookup*.
4. **Network profile.** Make sure it is Private.

```powershell
Set-NetConnectionProfile -InterfaceAlias "Ethernet" -NetworkCategory Private
```

### 2.6 Required firewall openings

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| PVWA, CPM, PSM, PSMP, PrivateArk Client | Vault | 1858 | TCP | CyberArk/PrivateArk communication with the Vault |
| PTA | Vault | 1858 | TCP/UDP | PTA integration (official "Network ports overview" table) |
| Vault | PTA | 11514 | UDP (syslog) | Vault events to PTA through `[SYSLOG]` in `DBParm.ini` |
| DR Vault | Primary Vault | 1858 | TCP | DR replication (the DR connects to the Primary; same CyberArk port) |
| Administrative jump server (PARClient) | Vault | 9022 | TCP | only if the Remote Control Agent is installed and authorized |
| Vault | SMTP relay | 25/587/465 | TCP | ENE notifications, if used |
| Vault | SIEM/syslog collector | 514 or a custom TLS port | UDP/TCP/TLS | audit log to the SOC or SIEM, if used |
| Vault | NTP server | 123 | UDP | time synchronization |
| Vault | LDAP/LDAPS or RADIUS | 389/636, 1812/1813 | TCP/UDP | enterprise authentication, only if in the design |
| Administrative jump server or console | Vault | hypervisor console, iLO, DRAC | varies | break-glass or console access; limit it to approved administrative subnets |

Open only the flows you really use. Port `1858` is the CyberArk default and changes if customized in `Vault.ini`.

## 3. Installation

### Step 1: Start

Run `Setup.exe` as a local administrator (right-click, *Run as administrator*).

### Step 2: Prerequisites

The wizard checks the prerequisites. If it reports something, install it and reboot before going on.

### Step 3: RDP

If you install over RDP, the wizard may show a dedicated message. Click **Yes** only if that is consistent with your approved runbook.

### Step 4: License agreement

Read and accept it following your company's procedures.

### Step 5: User information

| Field | Example |
|-------|---------|
| Name | Jane Doe |
| Company | Example Corp |

### Step 6: Mode

In the *Vault Installation Mode* window select **Standalone Vault installation**. The DR Vault is installed in the same mode: see [its chapter](02-vault-dr.md).

### Steps 7 and 8: Locations

- **Server files**: keep the default path unless your standards say otherwise.
- **Safes**: the path **must not be longer than 20 characters**.

### Step 9: License file

Provide the `.lic` file received through the authorized channel.

### Step 10: Keys

- The wizard generates the Vault keys, or asks where to find them: `server.key` (the Server Key, needed when the service starts), `recpub.key` and `recprv.key` (the Recovery, or Master, key pair used for recovery) and `backup.key`.
- Use the defaults or custom settings following the approved design (an HSM for the Server Key, if planned).

### Step 11: Remote Control Agent

Skip it unless the design includes it. Configure it only if approved in the remote administration model.

### Step 12: RabbitMQ

Install it if the architecture and the version in use call for it. Check the official documentation of the version in use.

### Step 13: Hardening

Do not select the option to skip hardening without confirming with the vendor's support first. Hardening changes the server's configuration significantly and **cannot be reversed**: going back means reinstalling the operating system.

### Steps 14 and 15: Confirm the paths

Confirm the paths and options from the design.

### Step 16: Passwords of the built-in users

The wizard asks for the passwords of the built-in **Master** user (the break-glass account) and **Administrator** user. Each must follow this policy:

- 6 to 39 characters
- at least one uppercase letter
- at least one lowercase letter
- at least one digit
- **none** of these: `% \ " & ^ >`

Generate the real passwords securely and keep them out of scripts and notes.

### Step 17: Finish

Select **No, I will restart my computer later**, then **Finish**. Reboot the server in the planned window.

## 4. Afterwards

### 4.1 Services

```powershell
Get-Service | Where-Object { $_.DisplayName -like "*PrivateArk*" -or $_.DisplayName -like "*CyberArk*" -or $_.DisplayName -like "*Cyber-Ark*" } |
    Select-Object DisplayName, Status, StartType | Format-Table -AutoSize
```

Expected, all Running:

- PrivateArk Database
- PrivateArk Server
- CyberArk Logic Container
- CyberArk Event Notification Engine
- CyberArk Hardened Windows Firewall

If a service is stopped, read the logs before going on.

### 4.2 Console

Open **PrivateArk Server** from the desktop. This message means the Vault's firewall is open to client communication:

```
ITAFW001I Firewall is open for client communication
```

### 4.3 Service accounts

The local accounts the Vault services use (the Logic Container's, for example) are created and configured by the installation wizard. Do **not** create or change them by hand, and they must not be members of `Administrators`. If a service does not start because of an account problem, use the release's official procedure (`CAVaultManager`) instead of recreating the user.

### 4.4 Securing the keys

The installation created the Vault keys. Two of them must be kept off the server:

| Key | File | Where it belongs |
|-----|------|------------------|
| **Master (Recovery) Key** | `recprv.key` | **Never on the Vault.** On protected media in a safe, under dual control. It is used only for recovery and a few extraordinary administrative operations |
| **Operator (Server) Key** | `server.key` | Needed **at every start** of the PrivateArk Server service. On removable media mounted only at startup, or in an HSM. Where it stays on disk, document the exception |

`recpub.key` and `backup.key` stay on the server: operation and backup need them. The paths of the keys are in `Conf\DBParm.ini` (`RecoveryPrvKey`, `ServerKey`, `RecoveryPubKey`, `BackupKey`).

## 5. Hardening

### 5.1 What hardening is

Hardening reduces the Vault's attack surface: it disables services that are not needed, limits ports and applies restrictive settings.

### 5.2 Applying it again by hand

After an upgrade, for example:

```powershell
# From the Server\Hardening folder, as administrator:
CAVaultHarden.exe StandardVault

# Or allowing RDP from one address:
CAVaultHarden.exe StandardVault /AllowRDP 192.0.2.10
```

- `StandardVault` is for standalone Primary-DR and Distributed Vaults; `HAVault` is for clustered Vaults.
- Without `/AllowRDP` there is no RDP access at all: you need the console. The flag takes a single IPv4 address; further addresses go in `DBParm.ini`.
- Before running it, the network profile must be Private and the firewall exceptions must be in the Vault's configuration file, not set by hand. **Running it again overwrites manual changes**, firewall rules included, which can lock you out.
- Reboot the server afterwards: the changes take effect only then.
- After adding a local Windows user to the Vault server, harden again.

### 5.3 What it changes

| Service or feature | Why |
|--------------------|-----|
| DHCP Client | not needed with a static IP |
| DNS Client | disabled: the Vault resolves names only through the `hosts` file |
| Windows Firewall | stays **on**, but the rules are managed by the Vault (the *CyberArk Hardened Windows Firewall* service): exceptions only through `DBParm.ini` (`AllowNonStandardFWAddresses`) |
| Remote Registry | smaller attack surface |
| NetBIOS | legacy protocol |
| SMBv1 | vulnerable legacy protocol |
| WinRM | remote access not needed on the Vault |

After hardening, the Vault **does not work as a domain member**. This is by design: it is the Vault's isolation model.

## 6. Troubleshooting

### 6.1 Connectivity

```powershell
# Locally
Test-NetConnection -ComputerName localhost -Port 1858

# From another machine
Test-NetConnection -ComputerName 192.0.2.100 -Port 1858
```

### 6.2 Logs

| Where | What |
|-------|------|
| `C:\Program Files (x86)\PrivateArk\Server\Logs\ITALog.log` | the main Vault log (startup, authentications, `ITA*` errors) |
| `C:\Program Files (x86)\PrivateArk\Server\Logs\Trace.d*` | detailed traces (only if the debug level is raised in `DBParm.ini`) |
| `C:\Program Files (x86)\PrivateArk\Server\Logs\CAVaultHarden.log` | the result of hardening |
| `C:\Program Files (x86)\PrivateArk\Server\Logs\CAVaultManager.log` | CAVaultManager operations (keys, configuration) |
| Event Viewer, Application | service errors at startup |

```powershell
Get-Content -Path "C:\Program Files (x86)\PrivateArk\Server\Logs\ITALog.log" -Tail 50 -Wait
```

### 6.3 Common problems

| Problem | Cause | Fix |
|---------|-------|-----|
| PrivateArk Server does not start | the Server Key (`server.key`) is not reachable: operator media not mounted, or HSM unreachable | mount the media or check the HSM, then start the service |
| Logic Container or ENE do not start | service accounts or local passwords out of step | check Event Viewer and use the official procedure (`CAVaultManager`) |
| Hardening failed | blocked services or a pending reboot | reboot, read `CAVaultHarden.log`, run it again |
| Connection refused | port 1858 closed | open the firewall flow |
| Password not accepted | it does not follow the policy | choose one with valid characters |

## Checklist

- [ ] .NET and VC++ installed
- [ ] Server rebooted when asked
- [ ] Local administrative account created
- [ ] Network profile is Private
- [ ] Installation completed
- [ ] Hardening applied
- [ ] All services Running
- [ ] The console opens with no errors
- [ ] Port 1858 listening

## Official references

- [Vault installation overview](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/introtovaultinstall.htm)
- [Vault hardening utility](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pasimp/utility-cavaultharden.htm)
- [Standard Vault ports and protocols](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20sysreq/standard%20ports%20-%20vault.htm)
- [Network ports overview](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20sysreq/network%20ports%20overview.htm)

For production, validate every step against the official documentation of the version in use.
