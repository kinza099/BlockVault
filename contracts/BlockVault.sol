// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title BlockVault
 * @notice Blockchain-Based Digital Evidence Integrity & Verification System.
 *         Stores immutable SHA-256 cryptographic hashes and evidence metadata
 *         on Ethereum Sepolia without storing actual evidence files on-chain.
 */
contract BlockVault {
    struct EvidenceRecord {
        string evidenceId;
        string sha256Hash;
        uint256 timestamp;
        address investigator;
        string category;
        bool exists;
    }

    mapping(string => EvidenceRecord) private records;
    string[] private evidenceIds;

    event EvidenceRegistered(
        string indexed evidenceIdIndexed,
        string evidenceId,
        string sha256Hash,
        address indexed investigator,
        string category,
        uint256 timestamp
    );

    event EvidenceVerified(
        string indexed evidenceIdIndexed,
        string evidenceId,
        address indexed verifier,
        bool isAuthentic,
        uint256 timestamp
    );

    /**
     * @notice Register a new digital evidence SHA-256 hash on-chain.
     *         Once registered, records are immutable and cannot be overwritten.
     */
    function registerEvidence(
        string calldata evidenceId,
        string calldata sha256Hash,
        string calldata category
    ) external {
        require(bytes(evidenceId).length > 0, "Evidence ID cannot be empty");
        require(bytes(sha256Hash).length == 64, "SHA-256 hash must be 64 hex characters");
        require(bytes(category).length > 0, "Category cannot be empty");
        require(!records[evidenceId].exists, "Evidence ID already registered");

        records[evidenceId] = EvidenceRecord({
            evidenceId: evidenceId,
            sha256Hash: sha256Hash,
            timestamp: block.timestamp,
            investigator: msg.sender,
            category: category,
            exists: true
        });

        evidenceIds.push(evidenceId);

        emit EvidenceRegistered(
            evidenceId,
            evidenceId,
            sha256Hash,
            msg.sender,
            category,
            block.timestamp
        );
    }

    /**
     * @notice Verify evidence integrity on-chain and emit an audit event.
     *         Does NOT modify or replace the original registered hash.
     */
    function verifyEvidence(
        string calldata evidenceId,
        string calldata submittedHash
    ) external returns (bool isAuthentic) {
        require(bytes(evidenceId).length > 0, "Evidence ID cannot be empty");
        require(bytes(submittedHash).length == 64, "SHA-256 hash must be 64 hex characters");
        require(records[evidenceId].exists, "Evidence ID does not exist");

        isAuthentic = (
            keccak256(abi.encodePacked(records[evidenceId].sha256Hash)) ==
            keccak256(abi.encodePacked(submittedHash))
        );

        emit EvidenceVerified(
            evidenceId,
            evidenceId,
            msg.sender,
            isAuthentic,
            block.timestamp
        );

        return isAuthentic;
    }

    /**
     * @notice Free view function (0 gas) to compare a submitted hash against the on-chain hash.
     */
    function checkIntegrity(
        string calldata evidenceId,
        string calldata submittedHash
    ) external view returns (bool isAuthentic, string memory originalHash) {
        require(records[evidenceId].exists, "Evidence ID does not exist");
        originalHash = records[evidenceId].sha256Hash;
        isAuthentic = (
            keccak256(abi.encodePacked(originalHash)) ==
            keccak256(abi.encodePacked(submittedHash))
        );
        return (isAuthentic, originalHash);
    }

    /**
     * @notice Retrieve full on-chain evidence metadata for a given Evidence ID.
     */
    function getEvidence(string calldata evidenceId)
        external
        view
        returns (
            string memory sha256Hash,
            uint256 timestamp,
            address investigator,
            string memory category,
            bool exists
        )
    {
        EvidenceRecord memory rec = records[evidenceId];
        return (
            rec.sha256Hash,
            rec.timestamp,
            rec.investigator,
            rec.category,
            rec.exists
        );
    }

    /**
     * @notice Check whether an Evidence ID has already been registered on-chain.
     */
    function evidenceExists(string calldata evidenceId) external view returns (bool) {
        return records[evidenceId].exists;
    }

    /**
     * @notice Return total number of registered evidence records on-chain.
     */
    function getTotalEvidenceCount() external view returns (uint256) {
        return evidenceIds.length;
    }
}
