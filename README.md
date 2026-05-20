# KyroOS Package Manager (KPM) — Community Repository

Welcome to the official community repository for **KPM (KyroOS Package Manager)**! This is a centralized space where developers and users can submit, share, and maintain software packages for KyroOS.

> [!IMPORTANT]
> To ensure the safety of all KyroOS users, every single package submission undergoes automated security scanning. Malicious code, spyware, or unauthorized binaries will be automatically rejected.

---

## 🛠️ How to Submit a Package

We welcome community contributions! To get your package into the official KPM repository, follow these steps:

1. **Fork** this repository.
2. Create a new directory under `packages/` named after your program (e.g., `packages/your-app-name/`).
3. Add your package configuration file (`kpm.json` / build script) and metadata.
4. Open a **Pull Request (PR)** against the `main` branch.

---

## 🛡️ Automated Security & Malware Verification

To protect the ecosystem, this repository uses an automated CI/CD pipeline (GitHub Actions) that triggers on every Pull Request. 

### What happens when you submit a PR?
* **Static Analysis:** The pipeline checks your package structure, syntax, and metadata.
* **Malware Scanning:** All binaries and scripts are automatically scanned using **ClamAV / VirusTotal CLI**.
* **Checksum Verification:** The system matches file hashes against known databases to prevent tampering.

If the pipeline flags a package as unsafe, the PR will be **automatically locked and closed**.

---

## 📝 Package Guidelines

Before submitting, make sure your package complies with the following rules:
* **No Pre-compiled Untrusted Binaries:** Whenever possible, packages should build from source or fetch binaries from official, trusted upstream mirrors.
* **Accurate Metadata:** Your package manifest must include correct descriptions, version tags, licenses, and architecture targets (e.g., `x86_64`).
* **No Obfuscation:** Scripts and build configurations must be human-readable. Obfuscated code will be manually rejected by maintainers.

---

## ⚖️ License

By contributing to this repository, you agree that your package configurations and metadata will be licensed under the **MIT License**. The software distributed by the packages remains under their respective upstream licenses.
