# PSM

[Home](../README.md)

Privileged Session Manager: isolation, recording and control of privileged sessions.

## What PSM is

![A PSM session: user, PSM, Vault and target](images/psm.svg)

*A PSM session: the user reaches PSM over RDP (3389) or through the HTML5 gateway (443); PSM takes the credential from the Vault, opens the session to the target with the native protocol and uploads the recording to the Vault.*

**PSM** isolates and records privileged sessions, giving controlled access to the targets without showing the credentials to the users.

## Prerequisites

Install PSM logged in to the server as a **domain user with local administrator rights**. RemoteApp support needs it.

1. Extract the PSM archive (for example to `C:\PSM`).
2. Use the automation script to install the RDS roles (Remote Desktop Session Host):

```powershell
cd C:\PSM\InstallationAutomation
.\Execute-Stage.ps1 "C:\PSM\InstallationAutomation\Prerequisites\prerequisitesConfig.xml"
```

3. Reboot the server when the script asks.
4. Give the right domain group (for example `CyberArk Vault Admins`) access to the session collection RDS created (Server Manager, Remote Desktop Services).

**RDS licences (CALs).** PSM uses Microsoft Remote Desktop Services. Without an RD Licensing server and its RDS CALs, the system works only during Microsoft's grace period. After that, PSM can stop accepting connections and block privileged sessions. Plan the licensing before production.

## Required firewall openings

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| Users or authorized jump servers | PSM | 3389 | RDP/TCP | RDP proxy access through PSM, with the RDP client |
| Users or load balancer | PSM HTML5 gateway | 443 | HTTPS | web access to the sessions, if the gateway is in the design |
| PSM | Vault/DR Vault | 1858 | TCP | CyberArk communication and upload of the recordings |
| PSM | PVWA | 443 | HTTPS | component registration and communication, where needed |
| PSM | Windows targets | 3389 | RDP/TCP | RDP sessions to managed servers |
| PSM | Linux and Unix targets | 22 or a custom SSH port | TCP | SSH sessions launched through PSM, if configured |
| PSM | Web and application targets | 80/443 or the application's port | TCP | web connectors, web consoles, database tools or published applications |
| PSM | NTP, DNS | 123, 53 | UDP/TCP | time, audit and name resolution |

Do not open direct user-to-target access when the aim is to force traffic through PSM: user rules end at PSM, or at the gateway.

## Installation

1. Run `Setup.exe` from the PSM installation folder as administrator.
2. Location: the default, `C:\Program Files (x86)\CyberArk\PSM`.
3. Recordings folder: a path sized for the recordings.
4. PVWA configuration safe: **PVWAConfig** (default).
5. Vault: address and port `1858`.
6. Skip the API gateway unless the design includes it.
7. Leave **"Harden the PSM server machine"** selected.
8. Reboot when it finishes.

### AppLocker, after the installation

CyberArk secures PSM with AppLocker.

1. Go to `C:\Program Files (x86)\CyberArk\PSM\Hardening`.
2. Edit `PSMConfigureApplocker.xml` to allow the applications you need (for example the PrivateArk Client or Google Chrome, by uncommenting their section).
3. Apply the rules:

```powershell
cd "C:\Program Files (x86)\CyberArk\PSM\Hardening"
Get-ExecutionPolicy                       # if Restricted, bypass for this process only
Set-ExecutionPolicy Bypass -Scope Process
.\PSMConfigureAppLocker.ps1
```

## Configuration

In PVWA:

1. **Administration, Options, Privileged Session Management, Configured PSM Servers**: the installed PSM is already there (the installer registers it); here you define further PSM servers and PSM groups for balancing.
2. **System Health, PSM**: it must show as *Connected*.

## Adding targets

There is no "Connections" entry: the target is the **account** onboarded in a safe, and the session starts from the account's *Connect* button. What can be opened is decided by the account's **platform**:

**Administration, Platform Management**, the platform, **UI & Workflows, Connection Components**: add `PSM-RDP`, `PSM-SSH`, `PSM-VNC`, `PSM-WinSCP` and so on, or a web connector (see [PSM for web applications](06b-psm-web-apps.md)).

## Troubleshooting

| Problem | Where to look |
|---------|---------------|
| The service does not start | the service account |
| Recordings do not work | disk space |

Logs: `C:\Program Files (x86)\CyberArk\PSM\Logs\`. `PSMConsole.log` has the user-facing errors (with `PSMSR*` and `PSMPS*` codes), `PSMTrace.log` the detail, `Logs\Components\` the logs of the single connectors (for example `PSMRDPClient`, `PSMWebAppDispatcher`). AppLocker: Event Viewer, *Applications and Services Logs, Microsoft, Windows, AppLocker*.

## Checklist

- [ ] RD Session Host installed
- [ ] PSM installed
- [ ] PSM connected
- [ ] RDP session tested

## Official references

- [PSM installation](https://docs.cyberark.com/pam-self-hosted/latest/en/content/landing%20pages/lp_installpsm.htm)
- [PSM architecture](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pasimp/psm-architecture.htm)

Use PSM recordings in line with your privacy, audit and security policies.
