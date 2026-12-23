# PTA 15.2 `Disconnected` after an upgrade: TLS certificate and trust on PVWA

[Back to the PTA chapter](08-pta.md)

A runbook for the cases where, after an upgrade to PTA 15.2, the integration between PTA and PVWA shows `Disconnected` because of DNS resolution or the TLS chain of trust.

Host names and addresses are documentation examples; serials and fingerprints are placeholders. Replace them with your approved values.


## 1. Symptoms and diagnosis

The integration state is:

```text
Disconnected
```

The checks can show one or both of these problems:

1. the DNS name of PTA or PVWA does not resolve correctly;
2. the HTTPS certificate PTA presents is not trusted by PVWA.

Example errors:

```text
SSL certificate problem: self signed certificate
CERT_E_UNTRUSTEDROOT
The certificate chain was issued by an authority that is not trusted
```

## 2. Example values

| Item | Example value |
|---|---|
| PTA hostname | `pta.example.internal` |
| PTA IP | `192.0.2.89` (TEST-NET-1) |
| PVWA hostname | `pvwa.example.internal` |
| PTA version | `15.2` |
| PTA operating system | RHEL |
| Lab PKI directory | `/root/pta-local-pki` |
| Lab CA | `Example PTA Root CA` |

Creating a private CA as described here is suitable **only for a lab**. In production use the corporate PKI, protect the CA key offline or in an HSM, and follow the approved processes for issuing, renewing and revoking.

## 3. Backup first

Log in to PTA and get a root shell following your procedures:

```bash
sudo su -
install -d -m 700 /root/pta-local-pki
cd /root/pta-local-pki
mkdir -p backup-$(date +%Y%m%d-%H%M%S)
```

Find the existing certificates:

```bash
find /etc /opt -type f \
  \( -iname "*.crt" -o -iname "*.cer" -o -iname "*.pem" \
     -o -iname "*.p12" -o -iname "*.pfx" \) \
  2>/dev/null | sort
```

Do not remove the previous certificate before installation and checks are done. Keep backups and passwords in an authorized vault.

## 4. Private root CA (lab only)

### 4.1 Private key

```bash
openssl genrsa \
  -aes256 \
  -out /root/pta-local-pki/rootCA.key \
  4096

chmod 600 /root/pta-local-pki/rootCA.key
openssl rsa -in /root/pta-local-pki/rootCA.key -check -noout
```

Expected output: `RSA key ok`. The password must not go into scripts or into a repository.

### 4.2 OpenSSL configuration

Create `/root/pta-local-pki/root-ca.cnf`:

```ini
[ req ]
prompt             = no
default_md         = sha256
distinguished_name = dn
x509_extensions    = v3_ca

[ dn ]
C  = US
ST = Example State
L  = Example City
O  = Example Organization
OU = IT
CN = Example PTA Root CA

[ v3_ca ]
subjectKeyIdentifier   = hash
authorityKeyIdentifier = keyid:always,issuer
basicConstraints       = critical,CA:true
keyUsage               = critical,keyCertSign,cRLSign
```

### 4.3 Root CA certificate

```bash
openssl req \
  -x509 \
  -new \
  -sha256 \
  -key /root/pta-local-pki/rootCA.key \
  -out /root/pta-local-pki/rootCA.crt \
  -days 3650 \
  -config /root/pta-local-pki/root-ca.cnf

chmod 644 /root/pta-local-pki/rootCA.crt

openssl x509 \
  -in /root/pta-local-pki/rootCA.crt \
  -noout -subject -issuer -serial -dates -fingerprint -sha256 -text
```

Check for `CA:TRUE`, `Certificate Sign` and `CRL Sign`.

## 5. PTA server certificate

### 5.1 Configuration and SANs

Create `/root/pta-local-pki/pta.cnf`:

```ini
[ req ]
prompt             = no
default_md         = sha256
distinguished_name = dn
req_extensions     = v3_req

[ dn ]
C  = US
ST = Example State
L  = Example City
O  = Example Organization
OU = IT
CN = pta.example.internal

[ v3_req ]
basicConstraints       = critical,CA:false
keyUsage               = critical,digitalSignature,keyEncipherment
extendedKeyUsage       = serverAuth
subjectKeyIdentifier   = hash
subjectAltName         = @alt_names

[ alt_names ]
DNS.1 = pta.example.internal
IP.1  = 192.0.2.89
```

The certificate must carry, among its SANs, the name PVWA really uses. The Common Name alone is not enough. If the integration always uses DNS, leave out the IP SAN.

### 5.2 Private key and CSR

```bash
openssl genrsa -out /root/pta-local-pki/pta-server.key 4096
chmod 600 /root/pta-local-pki/pta-server.key
openssl rsa -in /root/pta-local-pki/pta-server.key -check -noout

openssl req \
  -new \
  -sha256 \
  -key /root/pta-local-pki/pta-server.key \
  -out /root/pta-local-pki/pta-server.csr \
  -config /root/pta-local-pki/pta.cnf
```

Check the request and its SANs:

```bash
openssl req \
  -in /root/pta-local-pki/pta-server.csr \
  -noout -subject -verify -text

openssl req \
  -in /root/pta-local-pki/pta-server.csr \
  -noout -text | grep -A3 "Subject Alternative Name"
```

Expected output for the example data:

```text
DNS:pta.example.internal, IP Address:192.0.2.89
```

## 6. Signing the certificate

In production send the CSR to the corporate CA. In the lab only:

```bash
openssl x509 \
  -req \
  -sha256 \
  -in /root/pta-local-pki/pta-server.csr \
  -CA /root/pta-local-pki/rootCA.crt \
  -CAkey /root/pta-local-pki/rootCA.key \
  -CAcreateserial \
  -out /root/pta-local-pki/pta-server.crt \
  -days 365 \
  -extensions v3_req \
  -extfile /root/pta-local-pki/pta.cnf

chmod 644 /root/pta-local-pki/pta-server.crt
```

In production apply the validity your PKI policy defines and plan the renewal ahead of time.

## 7. Cryptographic checks

### 7.1 Chain, identity and EKU

```bash
openssl verify \
  -CAfile /root/pta-local-pki/rootCA.crt \
  /root/pta-local-pki/pta-server.crt
```

Expected output:

```text
/root/pta-local-pki/pta-server.crt: OK
```

```bash
openssl x509 \
  -in /root/pta-local-pki/pta-server.crt \
  -noout -subject -issuer -serial -dates -fingerprint -sha256 \
  -ext subjectAltName -ext extendedKeyUsage
```

Check CN, issuer, SANs and the EKU `TLS Web Server Authentication`.

### 7.2 Key and certificate match

```bash
openssl pkey \
  -in /root/pta-local-pki/pta-server.key \
  -pubout | openssl sha256

openssl x509 \
  -in /root/pta-local-pki/pta-server.crt \
  -pubkey -noout | openssl sha256
```

The two hashes must be identical.

## 8. Chain and PKCS#12

```bash
cat \
  /root/pta-local-pki/pta-server.crt \
  /root/pta-local-pki/rootCA.crt \
  > /root/pta-local-pki/pta-fullchain.crt

openssl pkcs12 \
  -export \
  -name "CyberArk PTA TLS" \
  -inkey /root/pta-local-pki/pta-server.key \
  -in /root/pta-local-pki/pta-server.crt \
  -certfile /root/pta-local-pki/rootCA.crt \
  -out /root/pta-local-pki/pta-fullchain.p12

chmod 600 /root/pta-local-pki/pta-fullchain.p12
openssl pkcs12 -in /root/pta-local-pki/pta-fullchain.p12 -info -noout
```

Use a strong temporary password. Never put private keys, passwords or PKCS#12/PFX files in a Git repository.

## 9. Installing it on PTA

Start the utility the release provides:

```bash
SSLCertificateInstallationUtil
```

If it is not in the `PATH`:

```bash
find /opt /etc -type f \
  -name "SSLCertificateInstallationUtil*" \
  2>/dev/null
```

When asked, enter:

```text
Specify PTA Server Certificate full path:
/root/pta-local-pki/pta-fullchain.p12
```

Enter the PKCS#12 password. Depending on the release, the utility may ask for a Vault administrator, update the PTA address or restart services. Do not interrupt it, and follow the CyberArk documentation for your version.

## 10. Checking the certificate PTA presents

```bash
openssl s_client \
  -connect 192.0.2.89:443 \
  -servername pta.example.internal \
  </dev/null 2>/dev/null | \
openssl x509 \
  -noout -subject -issuer -serial -dates -fingerprint -sha256 \
  -ext subjectAltName
```

Example:

```text
subject=... CN = pta.example.internal
issuer=... CN = Example PTA Root CA
serial=<CERTIFICATE_SERIAL>
notBefore=<VALID_FROM>
notAfter=<VALID_UNTIL>
SHA256 Fingerprint=<SHA256_FINGERPRINT>
X509v3 Subject Alternative Name:
    DNS:pta.example.internal, IP Address:192.0.2.89
```

Compare the fingerprint with the local file:

```bash
openssl x509 \
  -in /root/pta-local-pki/pta-server.crt \
  -noout -fingerprint -sha256
```

## 11. Checking the TLS chain

```bash
openssl s_client \
  -connect 192.0.2.89:443 \
  -servername pta.example.internal \
  -CAfile /root/pta-local-pki/rootCA.crt \
  -verify_return_error \
  </dev/null 2>&1 | \
grep -E "subject=|issuer=|Verify return code"
```

Expected output:

```text
subject=... CN = pta.example.internal
issuer=... CN = Example PTA Root CA
Verify return code: 0 (ok)
```

This confirms that PTA presents the new certificate and that the chain validates against the intended CA.

## 12. Moving the root CA safely

Move to PVWA **only** the public certificate `rootCA.crt`. Do not move `rootCA.key`, `pta-server.key` or `pta-fullchain.p12`.

```bash
scp /root/pta-local-pki/rootCA.crt \
  admin@admin-host.example.internal:/secure/path/
```

Example temporary location on PVWA:

```text
C:\Temp\Example-PTA-Root-CA.crt
```

Compare the X.509 SHA-256 fingerprint over a trusted channel. On PTA:

```bash
openssl x509 \
  -in /root/pta-local-pki/rootCA.crt \
  -noout -fingerprint -sha256
```

On PVWA, compute SHA-256 over the DER data:

```powershell
$cert = [System.Security.Cryptography.X509Certificates.X509Certificate2]::new(
    "C:\Temp\Example-PTA-Root-CA.crt"
)
$sha256 = [System.Security.Cryptography.SHA256]::Create()
([BitConverter]::ToString($sha256.ComputeHash($cert.RawData))).Replace('-', ':')
$sha256.Dispose()
```

`Get-FileHash` hashes the file, which differs between PEM and DER. To compare the X.509 fingerprint use `RawData`.

## 13. Importing it on PVWA

After checking the fingerprint, open PowerShell as administrator:

```powershell
Import-Certificate `
  -FilePath "C:\Temp\Example-PTA-Root-CA.crt" `
  -CertStoreLocation "Cert:\LocalMachine\Root"

Get-ChildItem Cert:\LocalMachine\Root |
Where-Object { $_.Subject -like "*CN=Example PTA Root CA*" } |
Format-List Subject, Issuer, Thumbprint, NotBefore, NotAfter
```

Or:

```cmd
certutil.exe -addstore -f Root C:\Temp\Example-PTA-Root-CA.crt
certutil.exe -store Root "Example PTA Root CA"
```

The right store is `Local Computer\Trusted Root Certification Authorities`. The current user's store is not enough for IIS and services.

## 14. DNS, network and HTTPS checks from PVWA

```powershell
Resolve-DnsName pta.example.internal
Test-NetConnection -ComputerName pta.example.internal -Port 443
curl.exe -v https://pta.example.internal/
```

Expected DNS and TCP output:

```text
Name             : pta.example.internal
IPAddress        : 192.0.2.89
TcpTestSucceeded : True
```

The name configured in CyberArk must match a SAN. If TCP fails, check routing, the Windows and RHEL firewalls, ACLs, the PTA port, proxies and load balancers.

An HTTP `401`, `403` or `404` does not necessarily mean a TLS problem: what matters is that there are no trust, chain or host name errors.

## 15. Controlled restart

A CA imported into the computer store is normally available at once. If PTA stays `Disconnected`, consider, in this order:

1. restarting the CyberArk component involved;
2. recycling the IIS application pool;
3. `iisreset`;
4. rebooting PVWA, as the last option.

In production, respect the change process and the maintenance window.

## 16. Final check in CyberArk

1. PTA shows as `Connected`.
2. No new TLS errors in the PTA and PVWA logs.
3. A functional test of PTA events.
4. Alerts are received and processed.

## 17. Quick troubleshooting

### The certificate and chain presented

```bash
openssl s_client \
  -connect pta.example.internal:443 \
  -servername pta.example.internal \
  -showcerts </dev/null
```

### Subject, issuer and SANs

```bash
openssl s_client \
  -connect pta.example.internal:443 \
  -servername pta.example.internal \
  </dev/null 2>/dev/null | \
openssl x509 -noout -subject -issuer -ext subjectAltName
```

### Expiry, and a 30-day check

```bash
openssl x509 \
  -in /root/pta-local-pki/pta-server.crt \
  -noout -dates

openssl x509 \
  -in /root/pta-local-pki/pta-server.crt \
  -checkend 2592000 -noout
```

### Chain and host name

```bash
openssl s_client \
  -connect pta.example.internal:443 \
  -servername pta.example.internal \
  -verify_hostname pta.example.internal \
  -CAfile /root/pta-local-pki/rootCA.crt \
  -verify_return_error </dev/null
```

### IP address, only if it is among the SANs

```bash
openssl s_client \
  -connect 192.0.2.89:443 \
  -verify_ip 192.0.2.89 \
  -CAfile /root/pta-local-pki/rootCA.crt \
  -verify_return_error </dev/null
```

## 18. Rollback

1. Identify the previous certificate.
2. Restore the previous PKCS#12 with the CyberArk utility.
3. Restart the PTA services required.
4. Check the certificate presented.
5. Remove the new root CA from PVWA only after confirming the rollback.

```powershell
$cert = Get-ChildItem Cert:\LocalMachine\Root |
Where-Object { $_.Subject -like "*CN=Example PTA Root CA*" }

$cert | Format-List Subject, Thumbprint

# Only after checking that no other service uses this CA
$cert | Remove-Item
```

## 19. Hardening for production

- Use a corporate CA; do not generate the root CA on PTA.
- Protect the CA key offline or in an HSM.
- Generate the server key on PTA or on a secure PKI system.
- Use at least RSA 3072/4096, or ECDSA P-256/P-384 if supported.
- Use SHA-256 or stronger, `CA:false` and the EKU `serverAuth`.
- Put in the SANs all the DNS names used, and only those.
- Avoid IP SANs when the product always communicates through DNS.
- Short validity, expiry monitoring and early renewal.
- Protect and delete the temporary copies of the PKCS#12.
- Check CRL or OCSP when the PKI provides them.
- Record serial, fingerprint and expiry in an authorized system, not in a public repository.
- Use change management, backups and a tested rollback.

Clean up the temporary file on PVWA:

```powershell
Remove-Item -Path "C:\Temp\Example-PTA-Root-CA.crt" -Force
```

## 20. Summary

The fix consists of:

1. a PTA certificate with consistent SANs;
2. a PKCS#12 with key, certificate and chain;
3. installation with the release's CyberArk utility;
4. checking the certificate presented, with `Verify return code: 0 (ok)`;
5. importing only the public CA into `LocalMachine\Root` on PVWA;
6. checking DNS, TCP, host name and HTTPS;
7. confirming that PTA shows `Connected`.


Adapt commands, paths and the utility's name to the installed release and to the official CyberArk documentation.
