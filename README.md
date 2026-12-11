# BlockVault — Blockchain-Based Digital Evidence Integrity & Verification System

![Solidity](https://img.shields.io/badge/Solidity-%5E0.8.20-363636?style=for-the-badge&logo=solidity)
![Network](https://img.shields.io/badge/Network-Ethereum_Sepolia-627eea?style=for-the-badge&logo=ethereum)
![Web3](https://img.shields.io/badge/Web3-MetaMask_%2B_ethers.js_v6-f6851b?style=for-the-badge)
![Backend](https://img.shields.io/badge/Backend-Python_Flask-0ea5e9?style=for-the-badge&logo=flask)
![Database](https://img.shields.io/badge/Database-SQLite-003b57?style=for-the-badge&logo=sqlite)
![Hashing](https://img.shields.io/badge/Integrity-SHA--256-10b981?style=for-the-badge)

> **Cybersecurity • Digital Forensics • SHA-256 Cryptographic Hashing • Ethereum Sepolia Smart Contract • Per-Wallet Data Isolation**

---

## Screenshots

### 1. Forensics & Integrity Dashboard
![BlockVault Dashboard](screenshots/dashboard.png)

### 2. Upload & Register Digital Evidence
![BlockVault Upload Evidence](screenshots/upload.png)

### 3. Official Web3 Wallet & Network Console
![BlockVault Wallet & Network Console](screenshots/wallet.png)

---

## 1. Architecture Overview

**BlockVault** protects digital forensic evidence (server logs, network captures, screenshots, documents, investigation reports) against unauthorized modification:

```mermaid
flowchart LR
    A[Investigator Browser] -->|MetaMask + ethers.js v6| B[BlockVault.sol on Sepolia]
    A -->|Upload / Verify / PDF| C[Flask Backend]
    C -->|SHA-256 + QR + ReportLab PDF| D[(uploads/ & reports/)]
    C -->|Per-Wallet Scoped Metadata| E[(SQLite blockvault.db)]
```

- **Off-Chain Secure File Storage (`uploads/`):** Actual evidence files remain off-chain on the Flask server (never uploaded to Ethereum).
- **Dual-Verified SHA-256 Hashing:** Both JavaScript Web Crypto API (`crypto.subtle.digest`) and Python `hashlib.sha256` compute a 64-character SHA-256 digest from the file's binary contents.
- **On-Chain Immutable Anchor (`contracts/BlockVault.sol`):** Only `evidenceId`, `sha256Hash`, `category`, `block.timestamp`, and `investigator` wallet address are anchored on **Ethereum Sepolia**.
- **Per-Wallet Data Isolation:** Switching MetaMask accounts automatically scopes Dashboard stats, Evidence Records, Activity History, and Reports to the active wallet address.

---

## 2. Key Features

- **Per-Wallet Forensics Isolation:** Each connected MetaMask wallet sees only its own registered evidence, verification history, and reports.
- **Drag-and-Drop Evidence Upload:** Supports `PDF`, `TXT`, `DOCX`, `JPG`, `JPEG`, `PNG`, and `LOG` (max 15 MB) with automatic unique Evidence IDs (`EV-YYYYMMDD-XXXXXX`) and instant SHA-256 hashing.
- **Tamper Detection (`AUTHENTIC` vs `TAMPERED`):** Re-hashes any submitted file and compares it against the immutable Sepolia smart contract record—modifying even 1 character triggers a red **TAMPERED** alert without altering the original blockchain record.
- **Official Web3 Wallet & Network Console (`/wallet`):** Displays active MetaMask address, live `SepoliaETH` balance, network check + 1-click **Switch to Sepolia**, Etherscan links, and live on-chain record count.
- **QR Code & Official PDF Verification Reports:** Generates a verification QR code per evidence record and downloadable **ReportLab PDF** forensic reports with dark-navy executive styling and cryptographic hash comparison.
- **Collapsible Cybersecurity Sidebar:** Smoothly open/close the navigation panel on both desktop and mobile viewports.

---

## 3. Smart Contract Details

- **Contract Name:** `BlockVault` (`contracts/BlockVault.sol`)
- **Network:** Ethereum Sepolia Testnet (`Chain ID: 11155111 / 0xaa36a7`)
- **Deployed Address:** `0x79041a12d2Cf0087D2C8e9213Fa7502208DE4088`
- **Explorer:** [View on Sepolia Etherscan](https://sepolia.etherscan.io/address/0x79041a12d2Cf0087D2C8e9213Fa7502208DE4088)
- **Core Functions:**
  - `registerEvidence(evidenceId, sha256Hash, category)` — Anchors immutable evidence hash & metadata on Sepolia (`EvidenceRegistered` event).
  - `verifyEvidence(evidenceId, submittedHash)` — Compares hash on-chain and emits `EvidenceVerified` without mutating the original record.
  - `checkIntegrity(evidenceId, submittedHash)` — Free `view` call returning `(isAuthentic, originalHash)`.
  - `getEvidence(evidenceId)` / `evidenceExists(evidenceId)` / `getTotalEvidenceCount()` — Read-only on-chain lookups.

---

## 4. Project Directory Structure

```text
BlockVault/
├── app.py                     # Flask application, API routes, SHA-256, QR & ReportLab PDF generator
├── requirements.txt           # Python dependencies (Flask, qrcode, Pillow, reportlab, python-dotenv)
├── .env.example               # Example environment variables
├── .gitignore                 # Excludes local DB, .env, __pycache__, and user uploads/reports
├── README.md                  # Project documentation, screenshots & testing guide
├── contracts/
│   └── BlockVault.sol         # Immutable Solidity ^0.8.20 smart contract
├── config/
│   └── contract_config.py     # Deployed Sepolia contract address, chain ID & ABI
├── database/
│   └── database.py            # Per-wallet SQLite schema & queries (evidence, verification_history, activity_history)
├── screenshots/
│   ├── dashboard.png          # Forensics & Integrity Dashboard screenshot
│   ├── upload.png             # Upload & Register Evidence screenshot
│   └── wallet.png             # Official Web3 Wallet & Network Console screenshot
├── static/
│   ├── css/style.css          # Dark-navy & cyan cybersecurity theme + collapsible sidebar
│   ├── js/blockchain.js       # MetaMask + Ethers.js v6 wallet, session sync & contract controller
│   ├── js/app.js              # Drag-and-drop upload, Web Crypto SHA-256 & verification UI
│   └── qrcodes/               # Generated QR PNGs linking to /verify?evidence_id=...
├── templates/
│   ├── base.html              # Collapsible sidebar, topbar, MetaMask status & wrong-network banner
│   ├── dashboard.html         # Live per-wallet stats, wallet/network cards & recent activity
│   ├── upload.html            # Drag-and-drop upload, SHA-256 generator & blockchain receipt
│   ├── verify.html            # Integrity verification against Sepolia & PDF report download
│   ├── records.html           # Searchable/filterable evidence table & details modal
│   ├── history.html           # Application activity timeline & verification attempts
│   ├── reports.html           # Downloadable PDF verification reports list
│   └── wallet.html            # Official Web3 Wallet & Network Console
├── uploads/                   # Secure off-chain evidence file storage
├── reports/                   # Generated PDF verification reports
└── instance/                  # SQLite database directory (auto-initialized)
```

---

## 5. Manual Smart Contract Deployment (Remix IDE)

1. Open **Remix IDE** (`https://remix.ethereum.org`) and create `BlockVault.sol`.
2. Paste the contents of `contracts/BlockVault.sol` and compile with Solidity **`0.8.20+`**.
3. Open **MetaMask**, switch to **Ethereum Sepolia Test Network**, and fund your wallet using a Sepolia faucet.
4. In Remix **Deploy & Run Transactions**, select **Injected Provider - MetaMask** and confirm **Sepolia (11155111)**.
5. Click **Deploy** and approve the transaction in MetaMask.
6. Copy the deployed **Contract Address** (and **Contract ABI** from the Solidity Compiler tab if modified) into `config/contract_config.py`.

---

## 6. Local Setup & Execution

```bash
git clone https://github.com/kinza099/BlockVault.git
cd BlockVault
pip install -r requirements.txt
python app.py
```

Open **`http://127.0.0.1:5000`** in Chrome/Edge with MetaMask installed on **Sepolia Testnet**.

---

## 7. Testing Guide (10 Core Test Cases)

| # | Test Case | Expected Output |
|---|---|---|
| 1 | **Upload & register a new evidence file** | SHA-256 hash computed, MetaMask signs `registerEvidence`, receipt + QR code displayed, and SQLite record saved. |
| 2 | **Verify original unmodified file** | Fresh SHA-256 matches Sepolia record; green **AUTHENTIC** banner + PDF report available. |
| 3 | **Modify 1 character & re-verify** | Fresh SHA-256 differs; red **TAMPERED** warning displayed while original blockchain hash remains unchanged. |
| 4 | **Verify unknown Evidence ID** | Contract returns `exists = false`; clear error message displayed. |
| 5 | **Upload unsupported file (`.exe`)** | Rejected with HTTP `400` and unsupported file type alert. |
| 6 | **Duplicate Evidence ID registration** | Smart contract reverts with `"Evidence ID already registered"`. |
| 7 | **Reject MetaMask transaction** | Catches `ACTION_REJECTED` (`4001`); no fake SQLite record saved. |
| 8 | **Wrong network in MetaMask** | Warning banner with **Switch to Sepolia** button appears. |
| 9 | **Insufficient Sepolia ETH** | Catches `INSUFFICIENT_FUNDS` and shows a clear gas error message. |
| 10 | **Download PDF Verification Report** | Downloads formatted ReportLab PDF with Evidence ID, hashes, result, wallet, and tx hash. |
