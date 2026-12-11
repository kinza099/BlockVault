/**
 * BlockVault Web3 & MetaMask Integration (Ethers.js v6)
 */

window.BlockVaultWeb3 = (() => {
  const cfg = window.BLOCKVAULT_CONFIG || {};
  const ZERO_ADDR = "0x0000000000000000000000000000000000000000";

  let provider = null;
  let signer = null;
  let contract = null;
  let currentAccount = null;
  let currentChainId = null;

  function shortAddress(addr) {
    if (!addr) return "Not Connected";
    return `${addr.slice(0, 6)}...${addr.slice(-4)}`;
  }

  function isContractConfigured() {
    return (
      cfg.contractAddress &&
      cfg.contractAddress.toLowerCase() !== ZERO_ADDR &&
      ethers.isAddress(cfg.contractAddress)
    );
  }

  function isSepolia() {
    return Number(currentChainId) === Number(cfg.sepoliaChainIdDec || 11155111);
  }

  function updateWalletUI() {
    const connectBtn = document.getElementById("connectWalletBtn");
    const sidebarBtn = document.getElementById("sidebarConnectBtn");
    const walletStatusEl = document.getElementById("walletStatusBadge");
    const networkStatusEl = document.getElementById("networkStatusBadge");
    const wrongNetBanner = document.getElementById("wrongNetworkBanner");
    const dashWalletEl = document.getElementById("dashWalletAddress");
    const dashNetworkEl = document.getElementById("dashNetworkName");

    if (currentAccount) {
      const label = shortAddress(currentAccount);
      if (connectBtn) {
        connectBtn.innerHTML = `<i class="fa-solid fa-wallet me-2"></i>${label}`;
        connectBtn.classList.remove("btn-outline-info");
        connectBtn.classList.add("btn-success");
      }
      if (sidebarBtn) {
        sidebarBtn.innerHTML = `<i class="fa-solid fa-circle-check text-success"></i><span>${label}</span>`;
      }
      if (walletStatusEl) {
        walletStatusEl.className = "bv-pill bv-pill-green";
        walletStatusEl.innerHTML = `<i class="fa-solid fa-link"></i> ${label}`;
      }
      if (dashWalletEl) dashWalletEl.textContent = currentAccount;
    } else {
      if (connectBtn) {
        connectBtn.innerHTML = `<i class="fa-solid fa-wallet me-2"></i>Connect MetaMask`;
        connectBtn.classList.remove("btn-success");
        connectBtn.classList.add("btn-outline-info");
      }
      if (sidebarBtn) {
        sidebarBtn.innerHTML = `<i class="fa-solid fa-wallet"></i><span>Connect Wallet</span>`;
      }
      if (walletStatusEl) {
        walletStatusEl.className = "bv-pill bv-pill-amber";
        walletStatusEl.innerHTML = `<i class="fa-solid fa-plug-circle-xmark"></i> Disconnected`;
      }
      if (dashWalletEl) dashWalletEl.textContent = "Not Connected";
    }

    if (networkStatusEl) {
      if (!currentAccount) {
        networkStatusEl.className = "bv-pill bv-pill-amber";
        networkStatusEl.innerHTML = `<i class="fa-solid fa-globe"></i> No Network`;
      } else if (isSepolia()) {
        networkStatusEl.className = "bv-pill bv-pill-cyan";
        networkStatusEl.innerHTML = `<i class="fa-solid fa-shield-halved"></i> Sepolia Testnet`;
      } else {
        networkStatusEl.className = "bv-pill bv-pill-red";
        networkStatusEl.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> Wrong Network (${currentChainId})`;
      }
    }

    if (dashNetworkEl) {
      dashNetworkEl.textContent = !currentAccount
        ? "Disconnected"
        : isSepolia()
        ? "Ethereum Sepolia Testnet"
        : `Wrong Network (Chain ID: ${currentChainId})`;
    }

    if (wrongNetBanner) {
      if (currentAccount && !isSepolia()) {
        wrongNetBanner.classList.remove("d-none");
      } else {
        wrongNetBanner.classList.add("d-none");
      }
    }
  }

  async function syncSessionWallet(account) {
    try {
      const res = await fetch("/api/set-wallet", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ wallet_address: account || "" }),
      });
      if (res.ok) {
        const data = await res.json();
        if (data.changed) {
          window.location.reload();
        }
      }
    } catch (_e) {
      // Ignore transient network errors during session sync
    }
  }

  async function updateWalletConsoleDetails() {
    const balEl = document.getElementById("walletConsoleBalance");
    const chainCountEl = document.getElementById("walletConsoleChainCount");
    const etherscanAddrLink = document.getElementById("walletEtherscanLink");

    if (etherscanAddrLink && currentAccount) {
      etherscanAddrLink.href = `${cfg.sepoliaExplorerBase || "https://sepolia.etherscan.io"}/address/${currentAccount}`;
      etherscanAddrLink.classList.remove("disabled");
    }
    if (balEl && provider && currentAccount) {
      try {
        const bal = await provider.getBalance(currentAccount);
        balEl.textContent = `${Number(ethers.formatEther(bal)).toFixed(5)} SepoliaETH`;
      } catch (_e) {
        balEl.textContent = "Unavailable";
      }
    }
    if (chainCountEl && contract && isSepolia()) {
      try {
        const count = await contract.getTotalEvidenceCount();
        chainCountEl.textContent = count.toString();
      } catch (_e) {
        chainCountEl.textContent = "—";
      }
    }
  }

  async function initProviderAndContract() {
    if (!window.ethereum) {
      updateWalletUI();
      return;
    }
    provider = new ethers.BrowserProvider(window.ethereum);
    const accounts = await provider.send("eth_accounts", []);
    const network = await provider.getNetwork();
    currentChainId = Number(network.chainId);

    if (accounts.length > 0) {
      currentAccount = ethers.getAddress(accounts[0]);
      signer = await provider.getSigner();
      if (isContractConfigured()) {
        contract = new ethers.Contract(cfg.contractAddress, cfg.contractAbi, signer);
      }
    } else {
      currentAccount = null;
      signer = null;
      contract = null;
    }
    updateWalletUI();
    await syncSessionWallet(currentAccount);
    await updateWalletConsoleDetails();
  }

  async function connectWallet() {
    if (!window.ethereum) {
      throw new Error(
        "MetaMask is not installed. Please install the MetaMask browser extension to continue."
      );
    }
    provider = new ethers.BrowserProvider(window.ethereum);
    const accounts = await provider.send("eth_requestAccounts", []);
    if (!accounts || accounts.length === 0) {
      throw new Error("No MetaMask account selected.");
    }
    currentAccount = ethers.getAddress(accounts[0]);
    const network = await provider.getNetwork();
    currentChainId = Number(network.chainId);
    signer = await provider.getSigner();

    if (isContractConfigured()) {
      contract = new ethers.Contract(cfg.contractAddress, cfg.contractAbi, signer);
    }
    updateWalletUI();
    await syncSessionWallet(currentAccount);
    await updateWalletConsoleDetails();
    return currentAccount;
  }

  async function switchToSepolia() {
    if (!window.ethereum) {
      throw new Error("MetaMask is not available.");
    }
    try {
      await window.ethereum.request({
        method: "wallet_switchEthereumChain",
        params: [{ chainId: cfg.sepoliaChainIdHex || "0xaa36a7" }],
      });
    } catch (err) {
      if (err.code === 4902) {
        await window.ethereum.request({
          method: "wallet_addEthereumChain",
          params: [
            {
              chainId: cfg.sepoliaChainIdHex || "0xaa36a7",
              chainName: "Ethereum Sepolia Testnet",
              nativeCurrency: { name: "SepoliaETH", symbol: "ETH", decimals: 18 },
              rpcUrls: ["https://ethereum-sepolia-rpc.publicnode.com"],
              blockExplorerUrls: ["https://sepolia.etherscan.io"],
            },
          ],
        });
      } else {
        throw err;
      }
    }
    await initProviderAndContract();
  }

  function formatBlockchainError(err) {
    if (!err) return "Unknown blockchain error.";
    if (err.code === "ACTION_REJECTED" || err.code === 4001) {
      return "Transaction was rejected in MetaMask.";
    }
    if (err.code === "INSUFFICIENT_FUNDS" || /insufficient funds/i.test(err.message || "")) {
      return "Insufficient Sepolia ETH in your wallet to pay gas fees.";
    }
    if (err.reason) return err.reason;
    if (err.shortMessage) return err.shortMessage;
    return err.message || "Blockchain operation failed.";
  }

  async function ensureReadyForContract() {
    if (!window.ethereum) {
      throw new Error("MetaMask is required for blockchain operations.");
    }
    if (!currentAccount) {
      await connectWallet();
    }
    if (!isSepolia()) {
      throw new Error("Wrong network detected. Please switch MetaMask to Ethereum Sepolia Testnet.");
    }
    if (!isContractConfigured()) {
      throw new Error(
        "Smart contract address is not configured yet. Deploy BlockVault.sol in Remix and set CONTRACT_ADDRESS in config/contract_config.py."
      );
    }
    if (!contract) {
      signer = await provider.getSigner();
      contract = new ethers.Contract(cfg.contractAddress, cfg.contractAbi, signer);
    }
  }

  async function registerEvidenceOnChain(evidenceId, sha256Hash, category) {
    await ensureReadyForContract();
    const tx = await contract.registerEvidence(evidenceId, sha256Hash, category);
    const receipt = await tx.wait();
    return {
      transactionHash: receipt.hash || tx.hash,
      walletAddress: currentAccount,
    };
  }

  async function getEvidenceFromChain(evidenceId) {
    await ensureReadyForContract();
    const res = await contract.getEvidence(evidenceId);
    return {
      sha256Hash: res[0],
      timestamp: Number(res[1]),
      investigator: res[2],
      category: res[3],
      exists: Boolean(res[4]),
    };
  }

  async function verifyEvidenceOnChainTx(evidenceId, submittedHash) {
    await ensureReadyForContract();
    const tx = await contract.verifyEvidence(evidenceId, submittedHash);
    const receipt = await tx.wait();
    return receipt.hash || tx.hash;
  }

  if (window.ethereum) {
    window.ethereum.on("accountsChanged", () => initProviderAndContract());
    window.ethereum.on("chainChanged", () => initProviderAndContract());
  }

  document.addEventListener("DOMContentLoaded", () => {
    initProviderAndContract();
    document.getElementById("connectWalletBtn")?.addEventListener("click", async () => {
      try {
        await connectWallet();
      } catch (e) {
        alert(formatBlockchainError(e));
      }
    });
    document.getElementById("sidebarConnectBtn")?.addEventListener("click", async (e) => {
      e.preventDefault();
      try {
        await connectWallet();
      } catch (err) {
        alert(formatBlockchainError(err));
      }
    });
    document.getElementById("switchSepoliaBtn")?.addEventListener("click", async () => {
      try {
        await switchToSepolia();
      } catch (err) {
        alert(formatBlockchainError(err));
      }
    });
  });

  return {
    connectWallet,
    switchToSepolia,
    registerEvidenceOnChain,
    getEvidenceFromChain,
    verifyEvidenceOnChainTx,
    formatBlockchainError,
    getAccount: () => currentAccount,
    isSepolia,
    isContractConfigured,
  };
})();
