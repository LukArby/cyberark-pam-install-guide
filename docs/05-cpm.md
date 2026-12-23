# CPM

[Home](../README.md)

Central Policy Manager: automatic management of the password life cycle.

## What CPM is

![CPM reads its work from the Vault and connects to the targets](images/cpm.svg)

*CPM reads from the Vault the accounts to manage and the platform policies, connects **itself** to the targets for Verify, Change and Reconcile, and writes the new password back to the Vault. The Vault never talks to the targets.*

**CPM** verifies, changes and reconciles the passwords of managed accounts, applying the policies defined in the Vault.

## Hardware and software prerequisites

- RAM: at least 4 GB
- Disk: at least two 80 GB volumes
- Network: it must reach the Vault on 1858 and the targets on their protocols (SSH 22, SQL 1433 and so on)

Check sizing, requirements and ports in the official documentation of the version in use.

## Required firewall openings

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| CPM | Vault/DR Vault | 1858 | TCP | component authentication, reading policies, updating account state |
| CPM | PVWA | 443 | HTTPS | required by the official table; from 15.0 CPM validates PVWA's TLS certificate during installation (`validatePVWASecureConnect`) |
| CPM | Linux and Unix targets | 22 or a custom SSH port | TCP | Verify, Change, Reconcile on SSH platforms |
| CPM | Windows targets, AD | 135, 139, 445 plus dynamic RPC; 389/636 for domain accounts over LDAP; 88 Kerberos | TCP | Windows platforms use SMB, RPC and WMI; WinRM is **not** CPM's default channel |
| CPM | Database targets | 1433, 1521, 3306 or custom | TCP | database credential rotation, only for enabled platforms |
| CPM | Devices, network appliances | the platform's port | TCP/UDP | routers, firewalls, hypervisors or managed applications |
| CPM | NTP, DNS | 123, 53 | UDP/TCP | time and name resolution, if used |

Turn "targets" into specific rules per platform: open only the ports of the systems CPM really manages.

## Installation

Prefer CyberArk's automation scripts when the package has them and they fit your runbook.

### 1. Preparing the operating system

Run the prerequisites of the release you are installing: the official "CPM installation requirements" page lists them, and the package's `InstallationAutomation` folder has the script that applies them.

If the installation path is longer than 260 characters (not a good idea), enable long paths in the registry before running the setup, then reboot:

```
HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Control\FileSystem\LongPathsEnabled = 1
```

### 2. Automated installation (suggested)

Open `CPM\InstallationAutomation\Installation\InstallationConfig.xml` and fill in the parameters (installation directory, user name, company). Then, in a PowerShell window opened as Administrator:

```powershell
cd "<package path>\InstallationAutomation\Installation"
.\CPMInstallation.ps1
```

This installs the binaries and the two Windows services: **CyberArk Password Manager** (CPM itself) and **CyberArk Central Policy Manager Scanner** (used by account discovery). At this point CPM is not yet registered with the Vault.

### 3. Registering the component

Open `CPM\InstallationAutomation\Registration\CPMRegisterComponentConfig.xml` and fill in the Vault's address and port, the Vault user, and the CPM's name (`PasswordManager` by default; use distinct names if there is more than one CPM). The installation directory must be the same one you set in `InstallationConfig.xml`. Then:

```powershell
cd "<package path>\InstallationAutomation\Registration"
.\CPMRegisterComponent.ps1
```

Run like this, the script asks for the Vault user's password in a Windows authentication window, which is the way to use by hand. For unattended runs it accepts the password as a secure string (`-spwdObj`). It also accepts it in clear text (`-pwd`): do not use that. Registration creates the `PasswordManager` user and the service safes and writes the credential file.

Restart the server, apply the CPM hardening from the package, and check in PVWA under *System Health* that CPM is connected.

## Configuration

In PVWA:

1. **System Health, CPM**: CPM must show as *Connected*.
2. **Administration, Platform Management**: assign to CPM the platforms to manage (each platform has the CPM's name under *Automatic Password Management, CPM*).
3. Every **safe** to manage must have CPM assigned (safe properties, *Enable automatic password management*).

## Password policy

Define length, complexity, rotation and reconciliation frequency from your company policy and from the limits of the targets.

**Legacy systems.** "Longer is better" is true in theory, but test the policy on the destination systems. Old network devices, old Solaris or Oracle servers and the like can have hard limits (14 or 16 characters at most, or no special characters). Check the limit before pushing long policies.

## Troubleshooting

| Problem | Where to look |
|---------|---------------|
| It does not connect | port 1858 |
| The service does not start | the service account |
| Actions blocked, or looping | antivirus exclusions |

**Antivirus exclusions.** CPM keeps running plugins and executables (`pmterminal.exe`, `CANetPlugin.exe` and others) to connect to the targets. With an XDR or antivirus product in place, the whole directory `C:\Program Files (x86)\CyberArk\Password Manager` **must** be excluded from real-time scanning, or password rotations start failing silently or get blocked. The exclusions must be approved by the security team and checked against the official documentation of the version in use and of the EDR vendor.

Logs: `C:\Program Files (x86)\CyberArk\Password Manager\Logs\`. `PMConsole.log` has the general state, `pm.log` and `pm_error.log` the operations and errors, `Logs\ThirdParty\` the plugins; the per-account logs are in `Logs\History`.

## Checklist

- [ ] PVWA installed
- [ ] CPM installed
- [ ] CPM connected
- [ ] Policy created
- [ ] Rotation tested

## Official references

- [CPM installation](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/cpm-install-main-intro.htm)
- [Standard CPM ports and protocols](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20sysreq/standard%20ports%20-%20cpm.htm)

Always test Verify, Change and Reconcile on a pilot set before extending the policies in production.
