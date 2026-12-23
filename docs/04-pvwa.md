# PVWA

[Home](../README.md)

Password Vault Web Access: the web interface for access to privileged credentials and for day-to-day management.

## 1. What PVWA is

![PVWA behind a load balancer](images/pvwa.svg)

*PVWA in high availability: every node is active behind the load balancer (active/active, no replication between nodes because the state is in the Vault), with session persistence towards the node.*

**PVWA** is the web interface through which authorized users and administrators request access to credentials, start privileged sessions and run operational workflows.

Check limits and scaling in the official documentation of the version in use.

## 2. Prerequisites

### 2.1 Operating system

- Windows Server 2016, 2019, 2022
- Windows Server 2025 (from version 15.2)

### 2.2 Required components

| Component | Version |
|-----------|---------|
| .NET Framework | 4.8 |
| Visual C++ Redistributable | 2015-2022 |
| IIS | 8.5 or later |
| PowerShell | 5.1 or later |

### 2.3 Hardware

| Resource | Minimum | Suggested |
|----------|---------|-----------|
| CPU | 4 cores | 8 or more |
| RAM | 8 GB | 16 GB or more |
| Disk | 50 GB | 100 GB |

### 2.4 Required firewall openings

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| Users, administrators, load balancer | PVWA | 443 | HTTPS | web access to `PasswordVault`; a trusted certificate in production |
| Users or load balancer | PVWA | 80 | HTTP | only as a redirect to HTTPS, or an approved temporary scenario |
| PVWA | Vault/DR Vault | 1858 | TCP | CyberArk communication with the Vault |
| PVWA | PTA | 443 | HTTPS | Threat Analytics integration (PTA REST API), if enabled |
| CPM, PSM, PSMP, PTA | PVWA | 443 | HTTPS | the components reach PVWA over HTTPS (official "Network ports overview" table; CPM 15.x also validates the certificate during installation) |
| PVWA | NTP server | 123 | UDP | time synchronization |
| PVWA | DNS, corporate proxy | 53, 8080/3128 or custom | TCP/UDP | name resolution or mediated access, only if in the design |

If PVWA sits behind a load balancer, open the flows from the VIP or the load balancer's subnet to the PVWA nodes, and keep the health checks consistent with the IIS configuration.

## 3. Preparation

### 3.1 Prerequisites script

Before installing PVWA, run the prerequisites script that comes in the `InstallationAutomation` folder of the PVWA package (`PVWA_Prerequisites.ps1` in the packages this guide was written on; check the name in yours). It configures IIS, TLS and the Windows features PVWA needs, and creates a self-signed certificate that you should replace with a trusted one after installation.

```powershell
# From the InstallationAutomation folder
.\PVWA_Prerequisites.ps1
```

The script enables the required Windows features (WCF, IIS and others), installs .NET 4.8 and hardens TLS by turning off the old protocols (TLS 1.0 and 1.1).

### 3.2 Reboot

```powershell
Restart-Computer    # if the prerequisites ask for it
```

### 3.3 Check that IIS is up

```powershell
Get-WindowsFeature -Name Web-Server
Get-Service -Name W3SVC
```

## 4. Installation

### Step 1: Start

Run `Setup.exe` as administrator.

### Step 2: What to install

Select **Password Vault Web Access**, the full interface. The *Mobile PVWA* option of old releases no longer exists.

### Step 3: Web details

| Field | Value |
|-------|-------|
| Website | Default Web Site |
| Application Name | PasswordVault |

### Step 4: Authentication

Choose the authentication methods to enable. They can be changed later under *Administration, Options, Authentication Methods*.

- **CyberArk**: always there, used by `Administrator` and the Vault's local users
- **LDAP**: AD users and groups, the most common case (it needs the [LDAP integration](10-integrations.md#1-ldap-and-active-directory))
- **Windows**: Integrated Windows Authentication on IIS (single sign-on with the domain session)
- **RADIUS**: MFA through a RADIUS server
- **SAML / OIDC**: single sign-on with an external identity provider
- **PKI**: client certificate

### Step 5: URL

```
https://pvwa.example.com/PasswordVault
```

### Step 6: Vault

| Field | Value |
|-------|-------|
| Vault Address | the Vault's IP address |
| Vault Port | 1858 (default) |

### Step 7: Credentials

Enter a Vault user with the privileges needed to register the component. Avoid shared credentials and use an approved process for keeping passwords.

### Step 8: Install

Click **Install** and wait. At the end the PVWA hardening script (`PVWA_Hardening.ps1`) runs automatically unless you clear the option: do not skip it in production.

### Step 9: Check

```powershell
Get-Service -Name W3SVC
Get-Website -Name "Default Web Site"
```

## 5. Afterwards

### 5.1 Log in

Open `https://<PVWA_SERVER>/PasswordVault`, log in with the credentials set during installation and check connectivity to the Vault.

### 5.2 Base configuration

1. **Session timeout**: 20 minutes by default; change it following your policy.
2. **Authentication providers**: configure AD/LDAP if planned.

### 5.3 TLS

For a test environment only:

```powershell
New-SelfSignedCertificate -DnsName "pvwa.example.com" -CertStoreLocation Cert:\LocalMachine\My
```

In production use certificates issued by a trusted CA. Self-signed certificates stay in controlled test environments.

### 5.4 High availability

For more than one PVWA:

1. Install a second PVWA node.
2. Configure a load balancer.
3. Configure a health check that tests PVWA itself over HTTPS, not just that IIS answers on 443. The vendor gives only general guidelines for load balancers and does not support the load balancer's configuration, so validate the check you choose on your release.

Two things about the load balancer:

- **Certificates.** The certificate on *every* PVWA node must not carry only the server's host name: it must have the load balancer's FQDN (for example `pam.example.com`) as a **Subject Alternative Name**, or you get trust errors.
- **Sticky sessions.** The load balancer must keep session affinity. If sessions jump from one node to another, users are logged out all the time.

## 6. Troubleshooting

### 6.1 Problems

| Problem | Cause | Fix |
|---------|-------|-----|
| Error 500 | IIS or application problem | check the application pool |
| Connection to the Vault fails | port 1858 closed | check the firewall rules |
| The certificate does not work | invalid certificate or untrusted chain | install the right certificate |
| The application does not start | permissions | check that the IIS user has its permissions |

### 6.2 Logs

| What | Where |
|------|-------|
| IIS | `C:\inetpub\logs\LogFiles\W3SVC1` |
| PVWA | `C:\CyberArk\Password Vault Web Access\Env\Log` (`CyberArkWebConsole.log`, `PVWA.log`, `CyberArkWebTrace.log`); the installation log is in `C:\CyberArk\Password Vault Web Access\Logs` |

```powershell
Get-Content -Path "C:\inetpub\logs\LogFiles\W3SVC1\*.log" -Tail 50
```

## Checklist

- [ ] Prerequisites script run
- [ ] Server rebooted
- [ ] PVWA installed
- [ ] IIS works
- [ ] Web access works
- [ ] Connection to the Vault works
- [ ] Authentication configured

## Official references

- [PVWA installation](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/pvwa-install-main-intro.htm)
- [Standard PVWA ports and protocols](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20sysreq/standard%20ports%20-%20pvwa.htm)

Validate PVWA with an access test, the health check and a look at the logs before handing it to users.
