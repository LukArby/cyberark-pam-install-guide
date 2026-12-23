# Operations and advanced security

[Home](../README.md)

Day-to-day use of CyberArk: safes, accounts, operational runbooks and protecting the most sensitive users.

## How CPM works: the password life cycle

**CPM** does more than change passwords. It has three functions:

1. **Verify.** CPM tries to log in to the target with the password it has in the Vault. If it fails, it raises a notification.
2. **Change.** CPM logs in to the target and changes the password to a new, randomly generated one, and syncs it to the Vault.
3. **Reconcile.** If the password in the Vault and the one on the target differ, CPM uses a privileged account (the reconcile account) to reset the target's password.

## Managing safes

**Safes** are the logical containers of accounts. Never create one safe for everything.

Good practice when creating them:

1. **Name.** Use a clear convention (for example `WIN_ADM_PROD`, `LNX_ROOT_STAGING`).
2. **CPM.** Always assign a CPM to the safe, or its passwords are never rotated.
3. **Members.**
   - **Managers** can add and remove users and change the safe's properties.
   - **Users** can see and use the accounts (through PSM).
   - **Auditors** can only see the logs and the recordings.

## Onboarding accounts: two examples

### A Windows domain account

- **Safe:** `Windows_Domain_Accounts`
- **Platform:** `Windows Domain Accounts`
- **Address:** the domain name (for example `example.com`)
- **Username:** `admin01`

### A local Windows account, with reconciliation

Often you do not know a server's local password. The answer is **reconciliation**.

- **Onboarding:** add the local administrator account (for example `localadmin`) pointing at the specific server (`srv01.example.com`).
- **Association:** in the account's properties, click **Associate** and choose a domain account onboarded earlier, with privileges in line with company policy.
- **Run:** click **Reconcile**. CPM uses the associated account to reset the password of `localadmin`.

## Advanced security: the Vault managing itself

For the strongest setup, CyberArk manages its own critical passwords.

### The LDAP bind account

The account the Vault uses to read Active Directory is a sensitive target.

- Onboard the bind account in a dedicated safe.
- Set the platform to change the password at night (`FromHour: 1`, `ToHour: 5`) to avoid disruption while users are synchronized.

### The Administrator user

The `Administrator` user created when the Vault was installed must not be used for everyday work.

- Create a safe `CyberArk_Administrators`.
- Add the `Administrator` account pointing at the Vault's address.
- From then on, to use it you go through CyberArk, or retrieve the password from the Vault under dual control. CPM rotates it regularly.

## Restricting interfaces (Authorized Interfaces)

To keep administrators from going around PSM with the desktop client:

1. Open the **PrivateArk Client**: **Tools, Administrative Tools, Directory Mapping**.
2. Edit the users' template.
3. Under **Authorized Interfaces**, remove everything except `PVWA` (web access), `PSM` (recorded sessions) and `PSMP` (SSH sessions).
4. Users who try to log in with the PrivateArk Client are refused.

## Base operational runbooks

### Daily health check

| Step | Action | Evidence |
|------|--------|----------|
| 1 | Check the state of the Vault, PVWA, CPM, PSM, PSMP and PTA services | screenshot or health export |
| 2 | Look for critical errors in the CyberArk and Windows logs | ticket or operations note |
| 3 | Check disk space on the Vault, PSM recordings, CPM and PTA | monitoring thresholds |
| 4 | Check the CPM rotation queues and the accounts in error | CPM report |
| 5 | Check open PTA and SIEM alerts | related SOC ticket |

### Onboarding an account

1. Create or pick the right safe.
2. Check owner, permissions and audit retention.
3. Onboard the account with the right platform.
4. Associate the CPM and, if needed, a reconcile account.
5. Run **Verify** and test a session through PSM or PSMP.
6. Document the result and update the CMDB or the PAM register.

### Manual password rotation

1. Open an authorized change or ticket.
2. Check the impact on applications and the operating window.
3. Start **Change** from PVWA or from the approved procedure.
4. Check CPM's result and access to the target.
5. Close the ticket with the evidence.

### Handling a CPM error

1. Identify the account, the platform and the error message.
2. Check connectivity from CPM to the target and to the Vault.
3. Check the password policy and the target's limits.
4. Run **Verify**; if it fails, consider **Reconcile**, with approval.
5. If the problem stays, collect the logs and escalate.

### DR failover

1. Declare the incident and approve the failover.
2. Check that the Primary is unavailable and the state of DR replication.
3. Run the DR promotion procedure of the version in use ([DR Vault](02-vault-dr.md#5-promotion)).
4. Validate PVWA, CPM, PSM, PSMP and PTA against the active Vault.
5. Document timeline, impact and the failback plan.

These runbooks are operational baselines. Check the technical steps in the official documentation of the version in use before running them in production.
