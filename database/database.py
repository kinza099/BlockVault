"""
BlockVault SQLite Database Layer
--------------------------------
Manages off-chain metadata, verification logs, and activity history in
instance/blockvault.db, scoped per MetaMask wallet address.
"""

import os
import sqlite3
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
DB_PATH = os.path.join(INSTANCE_DIR, "blockvault.db")


def get_connection() -> sqlite3.Connection:
    os.makedirs(INSTANCE_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Create all required tables and migrate missing columns safely."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS evidence (
                evidence_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_hash TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT DEFAULT '',
                file_size INTEGER NOT NULL,
                registration_timestamp TEXT NOT NULL,
                wallet_address TEXT NOT NULL,
                transaction_hash TEXT NOT NULL,
                blockchain_network TEXT NOT NULL,
                qr_path TEXT DEFAULT ''
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS verification_history (
                verification_id INTEGER PRIMARY KEY AUTOINCREMENT,
                evidence_id TEXT NOT NULL,
                uploaded_hash TEXT NOT NULL,
                original_hash TEXT NOT NULL,
                verification_status TEXT NOT NULL,
                verification_timestamp TEXT NOT NULL,
                wallet_address TEXT DEFAULT '',
                transaction_hash TEXT DEFAULT ''
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS activity_history (
                activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity_type TEXT NOT NULL,
                evidence_id TEXT NOT NULL,
                activity_timestamp TEXT NOT NULL,
                details TEXT NOT NULL,
                wallet_address TEXT DEFAULT ''
            );
            """
        )

        # Safe migration for existing DBs created before wallet_address was added to activity_history
        cols = [
            r[1]
            for r in conn.execute("PRAGMA table_info(activity_history)").fetchall()
        ]
        if "wallet_address" not in cols:
            conn.execute(
                "ALTER TABLE activity_history ADD COLUMN wallet_address TEXT DEFAULT '';"
            )
        conn.commit()


def insert_evidence(data: Dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO evidence (
                evidence_id, filename, file_path, file_hash, category,
                description, file_size, registration_timestamp,
                wallet_address, transaction_hash, blockchain_network, qr_path
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["evidence_id"],
                data["filename"],
                data["file_path"],
                data["file_hash"],
                data["category"],
                data.get("description", ""),
                data["file_size"],
                data["registration_timestamp"],
                data["wallet_address"].lower(),
                data["transaction_hash"],
                data["blockchain_network"],
                data.get("qr_path", ""),
            ),
        )
        conn.commit()


def get_evidence_by_id(evidence_id: str) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM evidence WHERE evidence_id = ?", (evidence_id,)
        ).fetchone()
        return dict(row) if row else None


def get_all_evidence(
    wallet_address: str = "", search: str = "", category: str = ""
) -> List[Dict[str, Any]]:
    if not wallet_address:
        return []

    wallet_norm = wallet_address.strip().lower()
    query = """
        SELECT e.*,
               (
                   SELECT vh.verification_status
                   FROM verification_history vh
                   WHERE vh.evidence_id = e.evidence_id
                     AND LOWER(vh.wallet_address) = ?
                   ORDER BY vh.verification_id DESC
                   LIMIT 1
               ) AS latest_status
        FROM evidence e
        WHERE LOWER(e.wallet_address) = ?
    """
    params: List[Any] = [wallet_norm, wallet_norm]
    if search:
        like = f"%{search}%"
        query += " AND (e.evidence_id LIKE ? OR e.filename LIKE ?)"
        params.extend([like, like])
    if category and category != "All":
        query += " AND e.category = ?"
        params.append(category)

    query += " ORDER BY e.registration_timestamp DESC"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def insert_verification(data: Dict[str, Any]) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO verification_history (
                evidence_id, uploaded_hash, original_hash,
                verification_status, verification_timestamp,
                wallet_address, transaction_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["evidence_id"],
                data["uploaded_hash"],
                data["original_hash"],
                data["verification_status"],
                data["verification_timestamp"],
                data.get("wallet_address", "").lower(),
                data.get("transaction_hash", ""),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def get_verification_by_id(verification_id: int) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT vh.*, e.filename, e.category, e.transaction_hash AS reg_tx_hash,
                   e.wallet_address AS investigator_wallet, e.blockchain_network
            FROM verification_history vh
            LEFT JOIN evidence e ON vh.evidence_id = e.evidence_id
            WHERE vh.verification_id = ?
            """,
            (verification_id,),
        ).fetchone()
        return dict(row) if row else None


def get_verification_history(
    wallet_address: str = "", limit: int = 100
) -> List[Dict[str, Any]]:
    if not wallet_address:
        return []
    wallet_norm = wallet_address.strip().lower()
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT vh.*, e.filename, e.category
            FROM verification_history vh
            LEFT JOIN evidence e ON vh.evidence_id = e.evidence_id
            WHERE LOWER(vh.wallet_address) = ?
            ORDER BY vh.verification_id DESC
            LIMIT ?
            """,
            (wallet_norm, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def insert_activity(
    activity_type: str,
    evidence_id: str,
    timestamp: str,
    details: str,
    wallet_address: str = "",
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO activity_history (
                activity_type, evidence_id, activity_timestamp, details, wallet_address
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (activity_type, evidence_id, timestamp, details, wallet_address.lower()),
        )
        conn.commit()


def get_activity_history(
    wallet_address: str = "", limit: int = 100
) -> List[Dict[str, Any]]:
    if not wallet_address:
        return []
    wallet_norm = wallet_address.strip().lower()
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM activity_history
            WHERE LOWER(wallet_address) = ?
            ORDER BY activity_id DESC
            LIMIT ?
            """,
            (wallet_norm, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def get_dashboard_stats(wallet_address: str = "") -> Dict[str, int]:
    if not wallet_address:
        return {
            "total_evidence": 0,
            "authentic_count": 0,
            "tampered_count": 0,
            "total_verifications": 0,
        }
    wallet_norm = wallet_address.strip().lower()
    with get_connection() as conn:
        total_evidence = conn.execute(
            "SELECT COUNT(*) FROM evidence WHERE LOWER(wallet_address) = ?",
            (wallet_norm,),
        ).fetchone()[0]
        total_verifications = conn.execute(
            "SELECT COUNT(*) FROM verification_history WHERE LOWER(wallet_address) = ?",
            (wallet_norm,),
        ).fetchone()[0]
        authentic_count = conn.execute(
            "SELECT COUNT(*) FROM verification_history WHERE LOWER(wallet_address) = ? AND verification_status = 'AUTHENTIC'",
            (wallet_norm,),
        ).fetchone()[0]
        tampered_count = conn.execute(
            "SELECT COUNT(*) FROM verification_history WHERE LOWER(wallet_address) = ? AND verification_status = 'TAMPERED'",
            (wallet_norm,),
        ).fetchone()[0]

    return {
        "total_evidence": total_evidence,
        "authentic_count": authentic_count,
        "tampered_count": tampered_count,
        "total_verifications": total_verifications,
    }
