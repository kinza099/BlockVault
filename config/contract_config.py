"""
BlockVault Smart Contract Configuration
---------------------------------------
After deploying contracts/BlockVault.sol manually in Remix IDE on the
Ethereum Sepolia Testnet, paste your deployed Contract Address below.
"""

import os

# Replace with your Remix-deployed BlockVault contract address on Sepolia
CONTRACT_ADDRESS = os.environ.get(
    "BLOCKVAULT_CONTRACT_ADDRESS",
    "0x79041a12d2Cf0087D2C8e9213Fa7502208DE4088",
)

SEPOLIA_CHAIN_ID_DEC = 11155111
SEPOLIA_CHAIN_ID_HEX = "0xaa36a7"
SEPOLIA_NETWORK_NAME = "Ethereum Sepolia Testnet"
SEPOLIA_EXPLORER_BASE = "https://sepolia.etherscan.io"

# Complete ABI matching contracts/BlockVault.sol
CONTRACT_ABI = [
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "internalType": "string", "name": "evidenceIdIndexed", "type": "string"},
            {"indexed": False, "internalType": "string", "name": "evidenceId", "type": "string"},
            {"indexed": False, "internalType": "string", "name": "sha256Hash", "type": "string"},
            {"indexed": True, "internalType": "address", "name": "investigator", "type": "address"},
            {"indexed": False, "internalType": "string", "name": "category", "type": "string"},
            {"indexed": False, "internalType": "uint256", "name": "timestamp", "type": "uint256"},
        ],
        "name": "EvidenceRegistered",
        "type": "event",
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "internalType": "string", "name": "evidenceIdIndexed", "type": "string"},
            {"indexed": False, "internalType": "string", "name": "evidenceId", "type": "string"},
            {"indexed": True, "internalType": "address", "name": "verifier", "type": "address"},
            {"indexed": False, "internalType": "bool", "name": "isAuthentic", "type": "bool"},
            {"indexed": False, "internalType": "uint256", "name": "timestamp", "type": "uint256"},
        ],
        "name": "EvidenceVerified",
        "type": "event",
    },
    {
        "inputs": [
            {"internalType": "string", "name": "evidenceId", "type": "string"},
            {"internalType": "string", "name": "submittedHash", "type": "string"},
        ],
        "name": "checkIntegrity",
        "outputs": [
            {"internalType": "bool", "name": "isAuthentic", "type": "bool"},
            {"internalType": "string", "name": "originalHash", "type": "string"},
        ],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "inputs": [{"internalType": "string", "name": "evidenceId", "type": "string"}],
        "name": "evidenceExists",
        "outputs": [{"internalType": "bool", "name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "inputs": [{"internalType": "string", "name": "evidenceId", "type": "string"}],
        "name": "getEvidence",
        "outputs": [
            {"internalType": "string", "name": "sha256Hash", "type": "string"},
            {"internalType": "uint256", "name": "timestamp", "type": "uint256"},
            {"internalType": "address", "name": "investigator", "type": "address"},
            {"internalType": "string", "name": "category", "type": "string"},
            {"internalType": "bool", "name": "exists", "type": "bool"},
        ],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "inputs": [],
        "name": "getTotalEvidenceCount",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "inputs": [
            {"internalType": "string", "name": "evidenceId", "type": "string"},
            {"internalType": "string", "name": "sha256Hash", "type": "string"},
            {"internalType": "string", "name": "category", "type": "string"},
        ],
        "name": "registerEvidence",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function",
    },
    {
        "inputs": [
            {"internalType": "string", "name": "evidenceId", "type": "string"},
            {"internalType": "string", "name": "submittedHash", "type": "string"},
        ],
        "name": "verifyEvidence",
        "outputs": [{"internalType": "bool", "name": "isAuthentic", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function",
    },
]
