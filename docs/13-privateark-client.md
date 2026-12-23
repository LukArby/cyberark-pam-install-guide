# PrivateArk Client

[Home](../README.md)

The PrivateArk Client is a privileged administrative tool. Install it only on authorized workstations or jump servers.

## 1. What it is for

The **PrivateArk Administrative Client** is the Vault's administrative interface. Many operational tasks are done in PVWA, but the client is still useful to:

- manage the Vault's lowest level
- manage users, groups and safes in specific administrative scenarios
- reach administrative areas PVWA does not expose

**Do not install the PrivateArk Client on the Vault server.** In this guide the Vault stays isolated. Install the client on a dedicated administrative jump server, in a secure network authorized to talk to the Vault on TCP 1858.

If the official documentation of the version in use calls for different initial tasks, validate the choice with the CyberArk and security teams and document the exception.

### 1.1 Required firewall openings

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| Jump server with the PrivateArk Client | Vault/DR Vault | 1858 | TCP | Vault administration through the CyberArk protocol |
| Administrator's workstation | Jump server | 3389 or the approved remote access port | RDP/VPN/console | access to the jump server, if the administration model includes it |
| Jump server | DNS, NTP | 53, 123 | UDP/TCP | name resolution and time |
| Jump server | Package repository, EDR, management | company ports | TCP/UDP | only for operating system management, patching and security |

Do not open `TCP/1858` from ordinary workstations: limit access to the Vault to the authorized administrative jump servers.

## 2. Installation

1. Take the installer (`setup.exe` or the MSI) from the CyberArk packages folder.
2. Copy it to the administrative jump server.
3. Run the setup as a local administrator.
4. Accept the license following your procedures and complete the installation.

## 3. First login

### Step 1: Configure the connection to the Vault

Open the PrivateArk Client.

1. Right-click in the empty area and choose **New, Server**.
2. Fill in:
   - **Server Name:** a descriptive name, for example `Vault-PROD`
   - **Server Address:** the Vault's address, or the approved VIP
   - **Server Port:** `1858`, unless a custom port is documented

### Step 2: Log on

1. Double-click the new server's icon.
2. It asks for user and password.
3. **Authentication Method:** leave `CyberArk`.
4. Use the authorized administrative user (`Administrator` at first), with its password.

If it does not work:

- check the credentials and the authentication method
- check that the firewall allows TCP 1858 from the jump server to the Vault
- check that the PrivateArk Server service is running

## 4. First actions

### A. Create a user for yourself

The `Administrator` user is not for everyday work.

1. Go to **Tools, Administrative Tools, Users and Groups**.
2. Click **New, User**.
3. Create a personal user, for example `AdminJane`.
4. Give it a complex password and force a change at first logon.
5. On the "Authorizations" tab, assign only the permissions needed, for example `Add Safes`, `Audit Users`, `Manage Directory Mapping`, if approved.

### B. Protect the Administrator user

The `Administrator` user should be used only for emergencies or controlled procedures. After creating the personal users and configuring PVWA, keep the `Administrator` password following an approved physical or digital process, and do not use it for everyday work.

Next: [PVWA](04-pvwa.md).
