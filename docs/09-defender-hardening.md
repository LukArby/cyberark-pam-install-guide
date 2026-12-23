# Windows Defender and endpoint controls

[Home](../README.md)

How to run Microsoft Defender, or another EDR or antivirus product, in a way that is compatible with CyberArk and approved by the security team.

## Premise

Do not disable Defender or an EDR in production without formal approval, a risk acceptance, and a reference to the official documentation of the version in use.

The aim is not to remove security controls. It is to avoid known interference with CyberArk processes, through supported, minimal and tracked configuration.

## The approach

1. Identify component, version and installation path.
2. Check the guidance from CyberArk and from the EDR or antivirus vendor.
3. Apply specific exclusions, not global ones, where approved.
4. Document the change: reason, owner, review date and rollback.
5. Validate the effect: a password rotation, a PSM session, PVWA access and the health checks.
6. Watch EDR events and CyberArk logs after the change.

## Disabling it completely

Consider it only if CyberArk requires it for the version in use, or if it is approved through a risk acceptance. Do not put generic disabling commands into standard runbooks.

## Specific exclusions

A model to adapt to the real paths and to the official guidance:

```powershell
# Replace with approved, verified paths
Add-MpPreference -ExclusionPath "<CYBERARK_INSTALL_PATH>"
Add-MpPreference -ExclusionPath "<CYBERARK_LOG_PATH>"

# Replace with processes approved by the documentation or the vendor
Add-MpPreference -ExclusionProcess "<CYBERARK_PROCESS_NAME>"
```

Do not exclude whole volumes or directories that are not CyberArk's. Do not exclude processes you have not identified.

## Components to assess

| Component | What to check | Note |
|-----------|---------------|------|
| Vault, DR, Satellite | Vault paths, logs, server processes | check the official documentation of the version in use |
| CPM | the Password Manager directory, plugins and rotation processes | test Verify, Change and Reconcile after the change |
| PSM | PSM components, browsers and WebDrivers, recordings | test RDP and web sessions, and AppLocker |
| PVWA | IIS and its application pool, the application directory and logs | test access and the health endpoint |
| PTA | the appliance and its services | check the model the release supports |

## Putting it back

```powershell
Set-MpPreference -DisableRealtimeMonitoring $false
Set-Service -Name WinDefend -StartupType Automatic
Start-Service -Name WinDefend
```

## Keep in mind

- Limit network access and administrative privileges.
- Keep logging, audit and EDR/SIEM monitoring.
- Review every exclusion periodically.
- Remove temporary exceptions when troubleshooting ends.
- Always document the security approval.

Endpoint exceptions must be minimal, approved and verifiable.
