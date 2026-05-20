
# KyroOS Package Manager (KPM) — Central Repository

Welcome to the official central repository for **KPM (KyroOS Package Manager)**! This repository hosts the community-driven package registry for KyroOS. 

To maximize speed and efficiency on the client-side, all available software is indexed inside a single, high-performance database file located in the root directory: [`packages.json`](./packages.json). When a user updates their local package database, KPM only needs to fetch this single light file.

> [!IMPORTANT]
> **Security is our top priority.** To protect KyroOS users and core infrastructure, every submission undergoes mandatory, automated multi-engine antivirus scanning via the VirusTotal API and strict integrity checks. Malicious or broken submissions will be blocked and rejected instantly.

---

## 📦 Database Structure (`packages.json`)

All applications must be registered inside the root `packages.json` array. Each package entry must strictly comply with the following JSON schema:

```json
{
  "packages": [
    {
      "name": "example-app",
      "version": "1.0.0",
      "description": "A brief, clear description of what the application does.",
      "architecture": "x86_64",
      "download_url": "[https://github.com/user/repo/releases/download/v1.0.0/binary](https://github.com/user/repo/releases/download/v1.0.0/binary)",
      "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "maintainer": "your_github_username"
    }
  ]
}

```

### Field Requirements:

* `name`: Lowercase, alphanumeric characters, hyphens allowed (no spaces).
* `download_url`: Must point **directly** to a static pre-compiled binary or archive (e.g., GitHub Releases). No redirectors or temporary hosting.
* `sha256`: The exact SHA-256 cryptographic checksum of the target file.

---

## 🛠️ How to Submit Your Package

We welcome your contributions! To add or update a package in the official KPM index, follow these steps:

1. **Fork** this repository to your personal account.
2. Edit the `packages.json` file in the root directory. Carefully append your package object to the end of the `"packages"` array.
3. Verify that your binary's direct download link works and compute its exact SHA-256 hash (`sha256sum your_file`).
4. Commit your changes and open a **Pull Request (PR)** against our `main` branch.

---

## 🛡️ Automated Malware Verification (CI/CD Pipeline)

When a Pull Request is opened, our GitHub Actions automated security pipeline wakes up to audit your contribution. The pipeline performs the following tasks in order:

```
[PR Opened] -> [JSON Syntax Check] -> [Fetch Binary] -> [SHA-256 Hash Match] -> [VirusTotal API Scan] -> [Merge/Reject]

```

1. **JSON Linting:** Validates the structural integrity of `packages.json` to prevent database corruption.
2. **Binary Fetching:** The runner temporarily downloads the compiled file directly from your provided `download_url`.
3. **Integrity Validation:** The runner calculates the SHA-256 of the fetched file and compares it with the `sha256` field you provided. If they do not match, the test fails immediately.
4. **VirusTotal Multi-Engine Scan:**
* The pipeline first queries VirusTotal's global database using the file's hash (instant check).
* If the file is unknown, it safely uploads the binary to be scanned by over 70+ industry-standard antivirus engines.
* If **even one** reputable engine flags the file as a Trojan, Malware, or Spyware, the workflow fails, the PR is locked, and the submission is **permanently rejected**.



---

## ⚠️ Submission Policies & Guardrails

To maintain high standards, please ensure your packages follow these rules:

* **No Obfuscation:** Any build scripts, configurations, or accompanying manifests must be fully human-readable.
* **Trusted Upstreams:** If you are packaging someone else's software, always fetch the binaries directly from their official release sources.
* **No Telemetry/Adware:** Packages containing hidden trackers, crypto-miners, or malicious modifications will result in a permanent ban of the contributor.

---

## ⚖️ License

By contributing to this repository, you agree that your package metadata, manifests, and configurations submitted here will be distributed under the **MIT License**. The underlying software distributed via the download links remains bound to its respective upstream license.


