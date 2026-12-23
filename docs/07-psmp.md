# PSMP

[Home](../README.md)

PSM for SSH, on Linux.

## What PSMP is

**PSM for SSH (PSMP)** is an SSH proxy on Linux. The user opens an SSH session *to PSMP* with the syntax `vaultuser@targetuser@target@psmp` (or starts it from PVWA); PSMP takes the credential from the Vault, opens the session to the target and records it. It is not "the Linux version of PSM": it covers only SSH, SCP and SFTP and, with the *PSMP AD Bridge*, access to targets with AD accounts.

## Preparing the server

On Linux there is no wizard: a parameters file (`psmpparms`) drives the package installation, then `vault.ini` and a credential file drive the setup script that registers the proxy.

RHEL, Rocky and Alma are supported depending on the release: check the operating system matrix of the version in use. The procedure below is the RPM "integrated mode" (PSMP and the CyberArk SSHD on the same machine), the standard documented method.

## Required firewall openings

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| Users or authorized jump servers | PSMP | 22 | SSH/TCP | SSH proxy access through PSM for SSH |
| PSMP | Vault/DR Vault | 1858 | TCP | CyberArk communication with the Vault |
| PSMP | PVWA | 443 | HTTPS | required by the official "Network ports overview" table |
| PSMP | Linux, Unix and network targets | 22 or a custom SSH port | SSH/TCP | SSH sessions to managed targets |
| PSMP | NTP, DNS | 123, 53 | UDP/TCP | time, audit and name resolution |
| Authorized administrators | PSMP | the approved OS management port | SSH/console | operating system management, limited to administrative subnets |

If targets use non-standard SSH ports, document them per platform and do not open generic ranges.

## Preparation

The steps below follow the current official procedure, which works in two stages: the package first, then a setup script that registers the proxy in the Vault. Older releases did it differently; see the note at the end of the installation.

1. Create an administrative user on the server. PSM for SSH takes over SSH logons, so you need a user that can still connect to the machine itself for management without being forwarded to a target. The official "PSM for SSH Administration" page describes how it is set up.
1. Enable SELinux before installing, if your policy uses it, so that the package installs its policy (on Red Hat and Rocky later than 7 install `policycoreutils-python-utils` first).
1. Copy the installation package to the server and extract it.
2. Prepare the parameters file and move it where the installer looks for it. Without it the package refuses to install.

```bash
cp psmpparms.sample psmpparms
vi psmpparms
mv psmpparms /var/tmp/psmpparms
```

The parameters to set:

```ini
AcceptCyberArkEULA=Yes
Hardening=Yes
EnableADBridge=No
```

`AcceptCyberArkEULA` must be `Yes` after you have read the licence. `Hardening` applies the proxy's hardening settings. Turn `EnableADBridge` on only if the design uses AD Bridge. The official page lists every parameter.

## Installation

Run as root, or with `sudo`.

1. Install the package. `-v` and `-h` only add progress output.

```bash
rpm -ivh CARKpsmp-<version>.<arch>.rpm
```

The installer keeps the server's own SSH daemon and plugs into it with its PAM and NSS modules. It ends with "Installation process was completed successfully" and with the instructions for the setup script.

2. Copy the example `vault.ini` and set the Vault's address. With a DR Vault, list the addresses separated by commas: the first is the one used to create the environment, the others are tried in order when it does not answer.

```bash
cp /opt/CARKpsmp/doc/examples/vault.ini .
vi vault.ini        # Address=192.0.2.10,192.0.2.20
```

3. Create the credential file of the Vault user that registers the component. The name must be `user.cred`. You are asked for the user name and the password, and whether to use the entropy file.

```bash
/opt/CARKpsmp/bin/createcredfile user.cred
history -c
```

4. Register the proxy in the Vault and start the service:

```bash
/opt/CARKpsmp/bin/psmp_setup.sh --finalize --vault-ini vault.ini --credfile user.cred
```

The output must end with "PSM for SSH service instance registered in Vault and enabled" and "All configuration tasks were completed successfully".

5. Check the result, then delete `user.cred` and rotate the password of the user you registered with.

```bash
systemctl status psmpsrv
cat /var/tmp/psmp_install.log
cat /var/opt/CARKpsmp/temp/psmp_setup.log
tail -50 /var/opt/CARKpsmp/logs/PSMPConsole.log
```

**Older releases.** Before the setup script existed, everything happened during the package installation: `vault.ini`, the `CreateCredFile` binary and `user.cred` stayed in the folder of the extracted files, `psmpparms` also carried `InstallationFolder`, `CreateVaultEnvironment` and `InstallCyberArkSSHD`, and a separate `CARKpsmp-infra` package came first. If your package has no `/opt/CARKpsmp/bin/psmp_setup.sh` after installation, you are on that procedure: follow the documentation of your release.

## Configuration in PVWA, and a test

**Nothing changes on the target**: PSMP connects as an ordinary SSH client with the credential taken from the Vault. To force traffic through PSMP you work on the firewall (users to targets on 22 closed, only PSMP to targets open) and on the users' *Authorized Interfaces*.

In PVWA:

1. **System Health, PSM for SSH**: PSMP must show as *Connected*.
2. **Platform Management**, the Unix platform, **UI & Workflows, Connection Components**: add `PSMP-SSH`, and `PSMP-SCP` or `PSMP-SFTP` if needed.

From a client:

```bash
ssh <vault_user>@<target_user>@<target>@<psmp>
# for example: ssh jane@root@srv01.example.com@psmp01.example.com
```

## Troubleshooting

| Where | What |
|-------|------|
| `/var/tmp/psmp_install.log` | the result of the RPM installation |
| `/var/opt/CARKpsmp/temp/psmp_setup.log` | the result of the setup script |
| `/var/opt/CARKpsmp/temp/EnvManager.log` | the creation of the proxy's environment in the Vault |
| `/var/opt/CARKpsmp/logs/PSMPConsole.log` | user-facing errors (`PSMPPS*` codes) |
| `/var/opt/CARKpsmp/logs/PSMPTrace.log` | session detail |
| `/var/opt/CARKpsmpadb/logs/` | AD Bridge logs, if enabled |

## Checklist

- [ ] Packages installed
- [ ] `vault.ini` configured
- [ ] Registration completed
- [ ] Service running
- [ ] SSH tested

## Official references

- [PSM for SSH installation](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/installing-the-privileged-session-manager-ssh-proxy.htm)
- [Connect through PSM for SSH](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pasimp/psso-pmsp.htm)

Check that your Linux distribution and the PSMP package are supported in the official documentation of the version in use.
