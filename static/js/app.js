/**
 * BlockVault Application UI & Cryptographic Hash Controller
 */

function showLoading(message = "Processing...") {
  const overlay = document.getElementById("loadingOverlay");
  const text = document.getElementById("loadingMessage");
  if (text) text.textContent = message;
  if (overlay) overlay.classList.add("show");
}

function hideLoading() {
  document.getElementById("loadingOverlay")?.classList.remove("show");
}

function showAlert(containerId, type, message) {
  const el = document.getElementById(containerId);
  if (!el) return;
  el.innerHTML = `
    <div class="alert alert-${type} alert-dismissible fade show" role="alert">
      ${message}
      <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    </div>
  `;
}

async function computeClientSHA256(file) {
  const buffer = await file.arrayBuffer();
  const hashBuffer = await crypto.subtle.digest("SHA-256", buffer);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map((b) => b.toString(16).padStart(2, "0")).join("");
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(2)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function copyText(text, btnEl) {
  navigator.clipboard.writeText(text).then(() => {
    if (btnEl) {
      const orig = btnEl.innerHTML;
      btnEl.innerHTML = `<i class="fa-solid fa-check text-success"></i> Copied`;
      setTimeout(() => (btnEl.innerHTML = orig), 1500);
    }
  });
}

// ==========================================
// UPLOAD & REGISTER PAGE
// ==========================================
document.addEventListener("DOMContentLoaded", () => {
  const sidebarToggle = document.getElementById("sidebarToggleBtn");
  const sidebar = document.getElementById("bvSidebar");
  if (localStorage.getItem("bv_sidebar_collapsed") === "1" && window.innerWidth >= 992) {
    document.body.classList.add("bv-sidebar-collapsed");
  }
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener("click", () => {
      if (window.innerWidth >= 992) {
        document.body.classList.toggle("bv-sidebar-collapsed");
        localStorage.setItem(
          "bv_sidebar_collapsed",
          document.body.classList.contains("bv-sidebar-collapsed") ? "1" : "0"
        );
      } else {
        sidebar.classList.toggle("open");
      }
    });
  }

  const uploadDropzone = document.getElementById("uploadDropzone");
  const uploadInput = document.getElementById("evidenceFileInput");
  const registerBtn = document.getElementById("registerEvidenceBtn");

  let preparedUpload = null;

  async function handleUploadSelection(file) {
    if (!file) return;
    const allowed = ["pdf", "txt", "docx", "jpg", "jpeg", "png", "log"];
    const ext = file.name.split(".").pop().toLowerCase();
    if (!allowed.includes(ext)) {
      showAlert("uploadAlertBox", "danger", "Unsupported file type. Allowed: PDF, TXT, DOCX, JPG, JPEG, PNG, LOG.");
      return;
    }
    if (file.size > 15 * 1024 * 1024) {
      showAlert("uploadAlertBox", "danger", "File exceeds maximum 15 MB size limit.");
      return;
    }

    showLoading("Generating SHA-256 cryptographic hash...");
    try {
      const clientHash = await computeClientSHA256(file);
      const formData = new FormData();
      formData.append("file", file);

      const res = await fetch("/api/prepare-upload", { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to prepare file.");

      if (data.file_hash !== clientHash) {
        throw new Error("Client and server SHA-256 hashes did not match.");
      }

      preparedUpload = data;
      document.getElementById("filePreviewBox").classList.remove("d-none");
      document.getElementById("metaEvidenceId").textContent = data.evidence_id;
      document.getElementById("metaFilename").textContent = data.filename;
      document.getElementById("metaFileSize").textContent = formatBytes(data.file_size);
      document.getElementById("metaFileType").textContent = ext.toUpperCase();
      document.getElementById("generatedSha256").textContent = data.file_hash;
      registerBtn.disabled = false;

      showAlert(
        "uploadAlertBox",
        "success",
        `SHA-256 hash generated successfully! Ready to register <strong>${data.evidence_id}</strong> on Ethereum Sepolia.`
      );
    } catch (err) {
      preparedUpload = null;
      registerBtn.disabled = true;
      showAlert("uploadAlertBox", "danger", err.message);
    } finally {
      hideLoading();
    }
  }

  if (uploadDropzone && uploadInput) {
    uploadDropzone.addEventListener("click", () => uploadInput.click());
    uploadInput.addEventListener("change", (e) => handleUploadSelection(e.target.files[0]));
    uploadDropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      uploadDropzone.classList.add("dragover");
    });
    uploadDropzone.addEventListener("dragleave", () => uploadDropzone.classList.remove("dragover"));
    uploadDropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      uploadDropzone.classList.remove("dragover");
      handleUploadSelection(e.dataTransfer.files[0]);
    });
  }

  document.getElementById("copyHashBtn")?.addEventListener("click", function () {
    const hash = document.getElementById("generatedSha256")?.textContent;
    if (hash) copyText(hash, this);
  });

  if (registerBtn) {
    registerBtn.addEventListener("click", async () => {
      if (!preparedUpload) return;
      const category = document.getElementById("evidenceCategory").value;
      const description = document.getElementById("evidenceDescription").value.trim();

      showLoading("Waiting for MetaMask approval & Sepolia confirmation...");
      try {
        const chainRes = await window.BlockVaultWeb3.registerEvidenceOnChain(
          preparedUpload.evidence_id,
          preparedUpload.file_hash,
          category
        );

        showLoading("Saving metadata & generating QR code...");
        const saveRes = await fetch("/api/register-evidence", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            evidence_id: preparedUpload.evidence_id,
            filename: preparedUpload.filename,
            file_size: preparedUpload.file_size,
            file_hash: preparedUpload.file_hash,
            staging_token: preparedUpload.staging_token,
            category,
            description,
            wallet_address: chainRes.walletAddress,
            transaction_hash: chainRes.transactionHash,
          }),
        });
        const saveData = await saveRes.json();
        if (!saveRes.ok) throw new Error(saveData.error || "Database save failed.");

        const receiptBox = document.getElementById("registrationReceiptBox");
        receiptBox.classList.remove("d-none");
        document.getElementById("recEvidenceId").textContent = preparedUpload.evidence_id;
        document.getElementById("recFilename").textContent = preparedUpload.filename;
        document.getElementById("recHash").textContent = preparedUpload.file_hash;
        document.getElementById("recDate").textContent = saveData.registration_timestamp;
        document.getElementById("recWallet").textContent = chainRes.walletAddress;
        document.getElementById("recTxHash").textContent = chainRes.transactionHash;
        document.getElementById("recTxLink").href = `https://sepolia.etherscan.io/tx/${chainRes.transactionHash}`;
        document.getElementById("recQrImg").src = `/static/${saveData.qr_path}`;

        showAlert(
          "uploadAlertBox",
          "success",
          `Evidence <strong>${preparedUpload.evidence_id}</strong> permanently registered on Ethereum Sepolia!`
        );
        registerBtn.disabled = true;
      } catch (err) {
        const msg = window.BlockVaultWeb3.formatBlockchainError(err);
        showAlert("uploadAlertBox", "danger", msg);
      } finally {
        hideLoading();
      }
    });
  }

  // ==========================================
  // VERIFY EVIDENCE PAGE
  // ==========================================
  const verifyForm = document.getElementById("verifyEvidenceForm");
  if (verifyForm) {
    verifyForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const evidenceId = document.getElementById("verifyEvidenceId").value.trim();
      const fileInput = document.getElementById("verifyFileInput");
      const recordOnChain = document.getElementById("recordVerifyOnChain")?.checked;
      const file = fileInput?.files[0];

      if (!evidenceId || !file) {
        showAlert("verifyAlertBox", "warning", "Please enter an Evidence ID and select a file.");
        return;
      }

      showLoading("Computing fresh SHA-256 hash & querying Sepolia Smart Contract...");
      try {
        const formData = new FormData();
        formData.append("file", file);
        const hashRes = await fetch("/api/hash-file", { method: "POST", body: formData });
        const hashData = await hashRes.json();
        if (!hashRes.ok) throw new Error(hashData.error || "Hashing failed.");

        const submittedHash = hashData.file_hash;
        const onChain = await window.BlockVaultWeb3.getEvidenceFromChain(evidenceId);

        if (!onChain.exists) {
          throw new Error(`Evidence ID "${evidenceId}" does not exist on the Sepolia smart contract.`);
        }

        const isAuthentic = submittedHash.toLowerCase() === onChain.sha256Hash.toLowerCase();
        const status = isAuthentic ? "AUTHENTIC" : "TAMPERED";

        let verifyTxHash = "";
        if (recordOnChain) {
          showLoading("Recording verification event on Sepolia via MetaMask...");
          verifyTxHash = await window.BlockVaultWeb3.verifyEvidenceOnChainTx(evidenceId, submittedHash);
        }

        const recRes = await fetch("/api/record-verification", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            evidence_id: evidenceId,
            uploaded_hash: submittedHash,
            original_hash: onChain.sha256Hash,
            verification_status: status,
            wallet_address: window.BlockVaultWeb3.getAccount() || "",
            transaction_hash: verifyTxHash,
          }),
        });
        const recData = await recRes.json();
        if (!recRes.ok) throw new Error(recData.error || "Failed to log verification.");

        const resultBox = document.getElementById("verifyResultBox");
        resultBox.classList.remove("d-none");
        const banner = document.getElementById("verifyStatusBanner");
        if (isAuthentic) {
          banner.className = "alert alert-success border-success";
          banner.innerHTML = `<h5 class="mb-1"><i class="fa-solid fa-circle-check me-2"></i>AUTHENTIC EVIDENCE</h5>
            <p class="mb-0 small">The uploaded file's SHA-256 hash matches the immutable Ethereum Sepolia blockchain record.</p>`;
        } else {
          banner.className = "alert alert-danger border-danger";
          banner.innerHTML = `<h5 class="mb-1"><i class="fa-solid fa-triangle-exclamation me-2"></i>TAMPERED / MODIFIED FILE DETECTED</h5>
            <p class="mb-0 small">The uploaded file's SHA-256 hash DOES NOT match the original blockchain hash. The file may have been modified.</p>`;
        }

        document.getElementById("resOriginalHash").textContent = onChain.sha256Hash;
        document.getElementById("resCurrentHash").textContent = submittedHash;
        document.getElementById("resInvestigator").textContent = onChain.investigator;
        document.getElementById("resCategory").textContent = onChain.category;
        document.getElementById("downloadPdfReportBtn").href = recData.report_url;
      } catch (err) {
        const msg = window.BlockVaultWeb3.formatBlockchainError(err);
        showAlert("verifyAlertBox", "danger", msg);
      } finally {
        hideLoading();
      }
    });
  }
});

// Evidence Details Modal on Records page
async function openEvidenceModal(evidenceId) {
  try {
    const res = await fetch(`/api/evidence/${encodeURIComponent(evidenceId)}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Unable to load evidence details.");

    document.getElementById("modalEvId").textContent = data.evidence_id;
    document.getElementById("modalFilename").textContent = data.filename;
    document.getElementById("modalCategory").textContent = data.category;
    document.getElementById("modalDesc").textContent = data.description || "—";
    document.getElementById("modalHash").textContent = data.file_hash;
    document.getElementById("modalWallet").textContent = data.wallet_address;
    document.getElementById("modalTx").textContent = data.transaction_hash;
    document.getElementById("modalTxLink").href = `https://sepolia.etherscan.io/tx/${data.transaction_hash}`;
    document.getElementById("modalQr").src = data.qr_path ? `/static/${data.qr_path}` : "";
    document.getElementById("modalVerifyLink").href = `/verify?evidence_id=${encodeURIComponent(data.evidence_id)}`;

    new bootstrap.Modal(document.getElementById("evidenceDetailModal")).show();
  } catch (err) {
    alert(err.message);
  }
}
