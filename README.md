# BlockVault – Blockchain-Based Digital Evidence Integrity & Verification System

> **Cybersecurity • Digital Forensics • SHA-256 Cryptographic Hashing • Ethereum Sepolia Smart Contract**

## 1. Architecture Overview

**BlockVault** protects digital forensic evidence (server logs, network captures, screenshots, documents, investigation reports) against unauthorized tampering:

- **Off-Chain Secure File Storage (`uploads/`):** Actual evidence files stay off-chain in Flask's protected `uploads/` directory (never stored on Ethereum).
- **Cryptographic Hashing (SHA-256):** Both client-side Web Crypto API (`crypto.subtle.digest`) and Python `hashlib.sha256` compute a 64-character SHA-256 digest of the file's exact binary contents.
- **On-Chain Immutable Anchor (`contracts/BlockVault.sol`):** Only the `evidenceId`, `sha256Hash`, `category`, `block.timestamp`, and `investigator` wallet address are stored on **Ethereum Sepolia** via MetaMask.
- **SQLite Audit & Metadata (`instance/blockvault.db`):** Stores off-chain file metadata, verification attempts, and activity logs—written only after blockchain transactions succeed.
- **QR Code & PDF Forensics Reports:** Generates a verification QR code per registered evidence item and downloadable **ReportLab PDF** verification reports.

---

## 2. Project Directory Structure

```text
BlockVault/
├── app.py                     # Main Flask application, API routes, SHA-256, QR & ReportLab PDF generator
├── requirements.txt           # Python dependencies (Flask, qrcode, Pillow, reportlab, python-dotenv)
├── .env.example               # Example environment variables (FLASK_SECRET_KEY, CONTRACT_ADDRESS)
├── README.md                  # Full documentation, Remix guide & test cases
├── contracts/
│   └── BlockVault.sol         # Immutable Solidity ^0.8.20 smart contract
├── config/
│   └── contract_config.py     # Deployed Sepolia contract address, chain ID & ABI
├── database/
│   └── database.py            # SQLite schema & query helpers (evidence, verification_history, activity_history)
├── static/
│   ├── css/style.css          # Dark-navy & cyan cybersecurity dashboard styling
│   ├── js/blockchain.js       # MetaMask + Ethers.js v6 wallet, network & contract controller
│   ├── js/app.js              # Drag-and-drop upload, Web Crypto SHA-256, verification & modal UI
│   ├── images/                # Static image assets
│   └── qrcodes/               # Generated QR PNGs linking to /verify?evidence_id=...
├── templates/
│   ├── base.html              # Sidebar navigation, topbar, MetaMask status & wrong-network banner
│   ├── dashboard.html         # Live stats cards, wallet/network status & recent activity
│   ├── upload.html            # Drag-and-drop upload, SHA-256 generator & blockchain registration receipt
│   ├── verify.html            # Integrity verification against Sepolia & PDF report download
│   ├── records.html           # Searchable/filterable evidence table & details modal
│   ├── history.html           # Application activity timeline & verification attempts
│   └── reports.html           # Downloadable PDF verification reports list
├── uploads/                   # Secure off-chain evidence file storage
├── reports/                   # Generated PDF verification reports
└── instance/
    └── blockvault.db          # SQLite database (auto-initialized on startup)
```

---

## 3. Manual Smart Contract Deployment (Remix IDE)

1. Open **Remix IDE** (`https://remix.ethereum.org`).
2. In the File Explorer, create a new file named **`BlockVault.sol`**.
3. Copy the complete code from `contracts/BlockVault.sol` and paste it into Remix.
4. Open the **Solidity Compiler** tab, select compiler **`0.8.20`** (or newer `0.8.x`), and click **Compile BlockVault.sol**.
5. Open your **MetaMask** browser extension.
6. Switch MetaMask to **Ethereum Sepolia Test Network** (enable *Show test networks* in MetaMask Settings → Advanced if hidden).
7. Obtain free **Sepolia Test ETH** from a legitimate Sepolia faucet (e.g., Google Cloud Web3 Faucet or Alchemy Sepolia Faucet).
8. In Remix, open the **Deploy & Run Transactions** tab and set **Environment** to **Injected Provider - MetaMask**.
9. Confirm Remix displays **Sepolia (11155111)** and your MetaMask wallet address.
10. Click **Deploy**.
11. Approve the deployment transaction in MetaMask and wait for confirmation.
12. Under **Deployed Contracts** in Remix, click the **Copy** icon next to `BLOCKVAULT AT 0x...` to copy the **Contract Address**.
13. To get the **Contract ABI** (if you ever recompile/modify it): go to the **Solidity Compiler** tab in Remix and click **Copy ABI** at the bottom. *(The matching ABI for `BlockVault.sol` is already pre-configured in `config/contract_config.py`.)*
14. Open `config/contract_config.py` (or `.env`) and set `CONTRACT_ADDRESS` to your deployed `0x...` address.

---

## 4. Local Setup & Running the Application

1. **Install Python dependencies:**
   ```bash
   cd BlockVault
   pip install -r requirements.txt
   ```
2. **Configure environment (optional but recommended):**
   - Copy `.env.example` to `.env` and set `FLASK_SECRET_KEY` and `BLOCKVAULT_CONTRACT_ADDRESS`.
   - Or paste your deployed address directly into `config/contract_config.py`.
3. **Database initialization:**
   - `instance/blockvault.db` is created automatically on startup via `init_db()`. You can also initialize it manually:
     ```bash
     python -c "from database.database import init_db; init_db(); print('DB ready')"
     ```
4. **Run the Flask server:**
   ```bash
   python app.py
   ```
5. Open **`http://127.0.0.1:5000`** in Chrome/Edge with MetaMask installed.

---

## 5. Complete Testing Guide (10 Required Test Cases)

| # | Test Case | Expected Output |
|---|---|---|
| 1 | **Upload & register a new evidence file** | SHA-256 hash is computed, MetaMask prompts to sign `registerEvidence`, transaction confirms on Sepolia, receipt + QR code appear, and record is saved in SQLite. |
| 2 | **Verify the original unmodified file** | Fresh SHA-256 matches the on-chain hash; green **AUTHENTIC** banner appears and verification is logged. |
| 3 | **Modify 1 character in the file and verify again** | Fresh SHA-256 differs completely from the on-chain hash; red **TAMPERED** warning appears while the original blockchain hash remains unchanged. |
| 4 | **Verify an unknown Evidence ID** | Smart contract `getEvidence` returns `exists = false`; clear error *"Evidence ID does not exist on the Sepolia smart contract"* is displayed. |
| 5 | **Upload an unsupported file type (e.g., `.exe`)** | Rejected on both frontend and `/api/prepare-upload` with an unsupported file type error. |
| 6 | **Try registering a duplicate Evidence ID** | Smart contract `require(!records[evidenceId].exists)` reverts with `"Evidence ID already registered"`. |
| 7 | **Reject MetaMask transaction** | App catches `ACTION_REJECTED` (`4001`), shows *"Transaction was rejected in MetaMask"*, and does NOT save a fake record in SQLite. |
| 8 | **Connect MetaMask to wrong network (e.g., Mainnet)** | Yellow warning banner appears with a **Switch to Sepolia** button; blockchain actions are blocked until switched. |
| 9 | **Test insufficient Sepolia ETH** | App catches `INSUFFICIENT_FUNDS` and displays *"Insufficient Sepolia ETH in your wallet to pay gas fees."* |
| 10 | **Generate PDF verification report** | Clicking **Download PDF Verification Report** downloads a formatted ReportLab PDF containing Project Name, Evidence ID, hashes, result, timestamp, wallet, and tx hash. |
