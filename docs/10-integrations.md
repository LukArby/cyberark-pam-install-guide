# Enterprise integrations

[Home](../README.md)

The base configuration that connects the Vault to the rest of the company: Active Directory, mail, SIEM, NTP.

## 1. LDAP and Active Directory

The LDAP integration cuts the manual management of CyberArk users and keeps them aligned with the company's groups.

### Prerequisites

- Name resolution: the Vault *must* resolve the domain controller's name. Edit `C:\Windows\System32\drivers\etc\hosts` on the Vault, adding the DC's address and host name (for example `192.0.2.2 dc01.example.com dc01`).
- A service user (bind account) in the domain, for example `bindaccount@example.com`.

### Firewall openings for LDAP

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| Vault/DR Vault | Domain controller | 636 | LDAPS/TCP | secure bind and user and group lookups; the suggested choice |
| Vault/DR Vault | Domain controller | 389 | LDAP/TCP | only if LDAPS is not available and the risk is approved |
| Vault/DR Vault | DNS | 53 | UDP/TCP | AD name resolution, if you do not rely on the `hosts` file alone |

### Procedure, in PVWA

1. Log in to PVWA as `Administrator`, with CyberArk authentication (not LDAP, of course).
2. Go to **Administration, User Provisioning, LDAP Integration**.
3. Click **New Domain** and fill in the wizard:
   - **Domain Name:** `example.com`
   - **Connect via:** `Secure connection (SSL)`, strongly suggested (LDAPS on port 636)
   - **Address:** `dc01.example.com`
   - **Bind User:** `bindaccount@example.com`, with the password supplied through a secure process
   - **Base Context:** `dc=example,dc=com`
4. On the **Directory Mapping** screen, define which AD groups map to which CyberArk roles (for example the AD group "Vault Admins" to the role "Vault Admins").
5. Test PVWA access with a domain user.

## 2. SMTP and ENE

The Event Notification Engine (ENE) is the service on the Vault that sends mail when passwords expire or anomalous events happen.

### Prerequisites

The **CyberArk Event Notification Engine** service is running on the Vault server.

### Firewall openings for SMTP

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| Vault/DR Vault | SMTP relay | 25 | SMTP/TCP | mail through an internal relay |
| Vault/DR Vault | SMTP relay | 587 | Submission/TCP | authenticated or STARTTLS submission, if used |
| Vault/DR Vault | SMTP relay | 465 | SMTPS/TCP | legacy encrypted SMTP, only if the relay requires it |

### Procedure, in PVWA

1. Log in to PVWA as an administrator.
2. Go to **Administration, Configuration Options** and click **Setup Wizard**.
3. Choose **Email Notifications** and fill in:
   - **SMTP Address:** the corporate SMTP server
   - **Sender Email:** the sender address (for example `vault-noreply@example.com`)
   - **SMTP Port:** `25`, or `587`/`465` depending on the encryption
4. Go on and send a test message.

For advanced changes to the mail templates, see *Administration, Notification Settings*.

## 3. SIEM and syslog

Getting the Vault's logs out to the SIEM is vital for the SOC analysts. The official list of supported formats is in [SIEM applications](https://docs.cyberark.com/pam-self-hosted/latest/en/content/security/siem%20applications.htm).

### Firewall openings for syslog

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| Vault, DR, Satellite Vault | Syslog collector | 514 | UDP/TCP | audit log to the SIEM |
| Vault, DR, Satellite Vault | Syslog collector | 6514 or custom | TLS/TCP | encrypted syslog, if the collector supports it |

### Procedure, on the Vault

1. Open the desktop of the **Primary Vault**.
2. Copy the XSL translator file that defines the log format: in `C:\Program Files (x86)\PrivateArk\Server\Syslog`, copy `Arcsight.sample.xsl` (or `Splunk.sample.xsl`) and rename it (for example `Arcsight_Example.xsl`).
3. Edit `C:\Program Files (x86)\PrivateArk\Server\Conf\DBParm.ini`: add or uncomment the `[SYSLOG]` section at the end of the file, with your collector's address:

```ini
[SYSLOG]
SyslogServerIP=192.0.2.20
SyslogServerPort=514
SyslogMessageCodeFilter=0-999
SyslogTranslatorFile=Syslog\Arcsight_Example.xsl
UseLegacySyslogFormat=No
```

4. Open `services.msc` and **restart the PrivateArk Server service**.
5. Read `ITALog.log` to make sure there are no syntax errors. A wrong `DBParm.ini` can keep the service from starting.

## 4. NTP

Time synchronization is needed for authentication, MFA, audit, SIEM correlation and DR replication. The Vault must be able to reach authorized NTP servers, under approved firewall rules.

### Firewall openings for NTP

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| Vault, DR, Satellite Vault | NTP server | 123 | UDP | time synchronization of the Vaults |
| PVWA, CPM, PSM, PSMP, PTA | NTP server | 123 | UDP | aligned timestamps for audit, sessions and troubleshooting |

### Procedure, on the Vault server

1. Allow the outbound traffic on the Vault's own firewall: open `C:\Program Files (x86)\PrivateArk\Server\Conf\DBParm.ini` and add an exception at the end (replace the address with your NTP server):

```ini
AllowNonStandardFWAddresses=[192.0.2.2],Yes,123:inbound/udp,123:outbound/udp
```

2. **Restart the PrivateArk Server service** to apply the rule.
3. In `services.msc`, find **Windows Time**, set it to `Automatic (Delayed Start)` and start it.
4. In PowerShell as administrator, force the synchronization with your server:

```powershell
w32tm /config /manualpeerlist:192.0.2.2 /syncfromflags:manual /reliable:YES /update
w32tm /resync
```

Validate every integration with functional tests, the logs and security approval.
