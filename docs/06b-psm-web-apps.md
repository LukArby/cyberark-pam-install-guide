# PSM for web applications (Chrome and Edge)

[Home](../README.md)

Setting up web connection components on PSM. You need them to record privileged access to web interfaces: cloud portals, routers, or PVWA itself.

## 1. Prerequisites: browser, WebDriver and framework

For PSM to drive a web page it needs the browser and its driver.

1. Install **Google Chrome** and/or **Microsoft Edge** on the PSM server.
2. Download the matching official WebDrivers: `chromedriver.exe` for Chrome, `msedgedriver.exe` for Edge. **The WebDriver's version must match the installed browser's version exactly** (Chrome 122 needs driver 122).
3. Put the driver files in PSM's components folder (usually `C:\Program Files (x86)\CyberArk\PSM\Components`).
4. **Framework.** CyberArk recommends the latest *Secure Web Application Connectors Framework* (updated from the CyberArk Marketplace). From version 14.6 Edge and the 64-bit dispatcher are supported natively.

### CyberArk packages to download

CyberArk splits into two packages what you need together in practice:

| Goal | Marketplace package | What it contains or enables |
|------|---------------------|-----------------------------|
| Create or import a generic web application platform in PVWA | **Web Application CPM Plugin Framework** | includes `Plugin.WebApp.Import.Platform-vXX.X.X.X-Master.zip`: the **Generic Web App Platform** to import under **Administration, Platform Management, Import Platform** |
| Run the browser session through PSM | **Secure Web Application Connectors Framework** | includes the web application dispatcher, the PSM files and components, and the connection component template, for example `PSM-WebAppSample` |

Suggested flow:

1. Download the **Web Application CPM Plugin Framework** from the CyberArk Marketplace.
2. Extract `Plugin.WebApp.Import.Platform-vXX.X.X.X-Master.zip`.
3. In PVWA go to **Administration, Platform Management, Import Platform** and import the Generic Web App Platform.
4. Duplicate the imported platform and rename it for the target web application.
5. Download the **Secure Web Application Connectors Framework**.
6. Install or update `CyberArk.PSM.WebAppDispatcher.exe`, the drivers and the web application components on the PSM server.
7. Duplicate or create the PSM web application connection component, starting from `PSM-WebAppSample` when available.
8. In the imported platform, under **UI & Workflows, Connection Components**, attach the connection component.

If in production you need only the PSM session and not password management for the web application, check the **Automatic Password Management** section after importing the platform. Turn off, or do not configure, verify, change and reconcile if CPM is not meant to run them; otherwise the platform may attempt operations you do not want.

## Required firewall openings

| Source | Destination | Port | Protocol | Reason, notes |
|--------|-------------|------|----------|---------------|
| Users or gateway | PSM | 3389 or 443 | RDP/HTTPS | entry to the PSM session, by RDP client or HTML5 gateway |
| PSM | Target web application | 80/443 or custom | HTTP/HTTPS | recorded browsing to the portal or web application |
| PSM | Corporate proxy | 8080/3128 or custom | TCP | mediated web egress, if the network requires it |
| PSM | DNS | 53 | UDP/TCP | resolution of the target applications' FQDNs |
| PSM | CRL, OCSP, CA endpoints | 80/443 | HTTP/HTTPS | TLS certificate validation, if policy requires it |
| PSM | Vault/DR Vault | 1858 | TCP | already required by the base PSM component |

For web connectors, record every target URL with FQDN, port and proxy: avoid generic openings to the Internet unless approved.

## 2. Hardening: AppLocker

This step is crucial. If AppLocker is not told to let the Chrome or Edge processes through, the connection fails when the browser opens.

1. Clear the read-only attribute of `C:\Program Files (x86)\CyberArk\PSM\Hardening\PSMConfigureApplocker.xml`.
2. Open it with a text editor.
3. **Google Chrome**: find its section and uncomment it. Check the executable's path: recent Chrome versions install under `C:\Program Files\`, no longer under `(x86)`.
4. **Microsoft Edge**: add or adapt a similar Publisher or Hash rule pointing at `msedge.exe`.
5. **WebDrivers**: make sure the file allows the drivers to run (`chromedriver.exe`, `msedgedriver.exe`).
6. Save.

On the PSM server, in PowerShell as **administrator**:

```powershell
cd "C:\Program Files (x86)\CyberArk\PSM\Hardening"
Get-ExecutionPolicy                       # if Restricted, bypass for this process only
Set-ExecutionPolicy Bypass -Scope Process
.\PSMConfigureAppLocker.ps1
```

## 3. Configuration in PVWA

1. In PVWA go to **Administration, Configuration Options, Options, Connection Components**.
2. Duplicate an existing web-based component (for example `PSM-WebApplication` or `PSM-PVWA-v10`) and rename it.
3. Under **Target Settings**, set `ClientApp`: `Chrome` for Chrome, `Edge` for Edge. Edge is validated on recent frameworks; do not try to force `IE`.
4. Under **Target Settings, Web Form Settings**, fill in `LogonURL` (the target web application's address) and the web form mapping.
5. Back in **Platform Management**, edit the target platform and add the new component under **UI & Workflows, Connection Components**.

### Forcing the 32-bit dispatcher

In some environments the web application dispatcher must run from the 32-bit folder, mostly when the browser, the driver or other installed components live under `Program Files (x86)`.

The parameter is on the **connection component**, not on the platform:

**Administration, Configuration Options, Options, Connection Components**, your web application component, **Target Settings**, `ClientDispatcher`

The 32-bit value:

```text
"{PSMComponentsFolder32}\CyberArk.PSM.WebAppDispatcher.exe" "{PSMComponentsFolder32}"
```

Not this one, if you need 32-bit:

```text
"{PSMComponentsFolder}\CyberArk.PSM.WebAppDispatcher.exe" "{PSMComponentsFolder}"
```

| Placeholder | Meaning |
|-------------|---------|
| `PSMComponentsFolder` | PSM's default components folder, often 64-bit with recent frameworks |
| `PSMComponentsFolder32` | PSM's 32-bit components folder |

On the PSM server check that the dispatcher, and the driver if you use an x86 one, exist here:

```text
C:\Program Files (x86)\CyberArk\PSM\Components\CyberArk.PSM.WebAppDispatcher.exe
C:\Program Files (x86)\CyberArk\PSM\Components\msedgedriver.exe
```

After the change, restart the PSM service:

```powershell
Restart-Service "CyberArk Privileged Session Manager"
```

## Notes and recurring problems

| Problem or note | Detail, fix |
|-----------------|-------------|
| **HTTPS-first and incognito** | Chrome and Edge releases after 127 can force HTTPS in incognito mode. The web dispatcher works in incognito so that nothing is cached between sessions, so `http://` targets can be blocked. Consider a dedicated group policy on the PSM server, approved by the security team |
| **Constant versioning** | Chrome and Edge update often. When the browser changes version, compatibility with the WebDriver can break. Turn off browser auto-update only if policy allows it, or automate the driver update with an approved tool such as CyberArk's *WebDriverUpdater* |
| **Black screen, PSM error** | `Failed to initialize web browser` can mean AppLocker blocked it. Review the file from section 2, or set AppLocker to audit mode only during authorized troubleshooting |
| **No web application platform to duplicate** | If **Platform Management** shows no generic web application platform, download the **Web Application CPM Plugin Framework** and import `Plugin.WebApp.Import.Platform-vXX.X.X.X-Master.zip`. The PSM package provides the connection component, not the platform |
| **The dispatcher starts from the wrong folder** | Check `ClientDispatcher` in the connection component. To force 32-bit use the `PSMComponentsFolder32` value above |

## Official references

- [Configure the PSM server for web applications](https://docs.cyberark.com/pam-self-hosted/latest/en/content/pas%20inst/install_configurepsmservermachineforwebapps.htm)
- CyberArk Marketplace: **Web Application CPM Plugin Framework**
- CyberArk Marketplace: **Secure Web Application Connectors Framework**

Validate every web connector with a functional test and an AppLocker review before production.
