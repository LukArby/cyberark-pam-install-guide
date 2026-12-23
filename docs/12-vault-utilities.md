# Vault utilities

[Home](../README.md)

The tools for backup, audit export and controlled remote administration of the Vault.

## Required firewall openings

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| PAReplicate server | Vault/DR Vault | 1858 | TCP | logical backup through the CyberArk protocol |
| EVD server | Vault/DR Vault | 1858 | TCP | authorized export of audit and data from the Vault |
| Administrative jump server (PARClient) | Vault | the configured Remote Control port | TCP | remote control of the Vault, only if the Remote Control Agent is in the design and authorized |
| Utility server | Backup repository, SIEM, data lake | company ports | TCP/UDP | copy of encrypted output, CSV or logs to authorized systems |
| Utility server | DNS, NTP | 53, 123 | UDP/TCP | name resolution and time |

Install these utilities only on dedicated administrative servers, and open `TCP/1858` only from approved subnets.

## 1. Vault Backup Utility (PAReplicate)

The Vault is not to be treated as an ordinary database: you do not back up the server's files hot with a backup agent. For a logical backup you use the native tool **PAReplicate** (the *Vault Backup Utility*), following the official documentation and your runbook.

### How it works

The replicate utility reads the encrypted files from the Vault and copies them, still encrypted, to a staging server that the company's backup system then picks up.

**Where to install it:** on a secure, dedicated machine that ordinary users cannot reach, included in the enterprise backup system.

### Quick setup

1. Install the **Vault Backup Utility** from the package (`Backup\setup.exe`) on the backup server: it creates `C:\Program Files (x86)\PrivateArk\Replicate` with `PAReplicate.exe`, `Vault.ini` and `PAReplicate.ini`.
2. From the PrivateArk Client, create a dedicated user (for example `Backup`) with CyberArk authentication and add it to the built-in **Backup Users** group, which already has *Backup all Safes*.
3. On the backup server, create the credential file with the included utility:

```cmd
CreateCredFile.exe user.cred Password /username Backup /password <asked at the prompt> /EntropyFile
```

4. Configure `Vault.ini` (the Vault's address and port) and `PAReplicate.ini` (`BackupDir`, retention), then run:

```cmd
PAReplicate.exe Vault.ini /LogonFromFile user.cred /FullBackup
```

Without `/FullBackup` the backup is incremental (only the safes that changed). The log is `Replicate\PAReplicate.log`. Schedule it with Task Scheduler: a weekly full backup plus incrementals.

For the complete procedure, see the official documentation. A backup must be tested periodically with a controlled restore.

## 2. EVD (Export Vault Data)

EVD exports data and audit logs for control, reporting and integration with analysis tools.

The **Export Vault Data** utility connects to the Vault, extracts audit logs and authorized data, and produces CSV or TXT files a SIEM, a data lake or reporting tools can use.

### Base configuration

1. Take the `ExportVaultData` folder from the CyberArk package.
2. In the PrivateArk Client, create a user `EVDUser` in the `Auditors` group (better than using the built-in `Auditor` user).
3. From the console of the server where you put EVD (it can be the backup machine):

```cmd
ExportVaultData \VaultFile="Vault.ini" \CredFile="EVDUser.cred" \Target=File \SafesList="C:\AuditData\SafesList.txt" \LogList="C:\AuditData\LogList.txt"
```

Each report is asked for by name and gets its own output file: `\SafesList`, `\UsersList`, `\FilesList`, `\LogList` and so on, and at least one is required. With `\Target=MSSQL` the reports go to a SQL Server database instead, and you add `\DBServerName`. The backslash syntax is EVD's own. The full list of reports and parameters is in the official documentation of your release.

4. Schedule it with Task Scheduler, following your audit, retention and file protection policies.

## 3. Remote Control Client (PARClient)

**PARClient** can be used for controlled remote administration when the design includes it. Through the Remote Control Agent it sends stop and start commands, or checks the Vault's state, without RDP or WMI, if the security model approves it.

- It is not mandatory.
- In highly segregated or air-gapped environments it can be left out in favour of console access.
- On the Vault side you need the **Remote Control Agent** (an option of the Vault setup; the *Cyber-Ark Remote Control Agent* service listens on **TCP/9022** and is configured in `Conf\PARagent.ini` with the list of allowed addresses).
- On the client side you use `PARClient.exe` (in the *Remote Control Client* package), usually from the administrative jump server:

```cmd
PARClient.exe <VAULT_IP> /Port 9022 /C "status vault"
PARClient.exe <VAULT_IP> /Port 9022 /C "stop vault"
PARClient.exe <VAULT_IP> /Port 9022 /C "status padr"
```

The general form is `PARClient <machine[/password]> [/Port <port>] [/C "command"]`. Leave the password out of the command line and type it at the prompt, or use a password file (`/CreatePassFile`, `/UsePassFile`). 9022 is the default port. The same client also drives the DR service (`padr`), ENE and the cluster manager.
