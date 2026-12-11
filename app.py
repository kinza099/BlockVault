"""
BlockVault – Blockchain-Based Digital Evidence Integrity & Verification System
Main Flask Application
"""

import hashlib
import os
import re
import secrets
import shutil
from datetime import datetime, timezone
from typing import Optional

import qrcode
from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    jsonify,
    render_template,
    request,
    send_file,
    session,
)
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from werkzeug.utils import secure_filename

from config.contract_config import (
    CONTRACT_ABI,
    CONTRACT_ADDRESS,
    SEPOLIA_CHAIN_ID_DEC,
    SEPOLIA_CHAIN_ID_HEX,
    SEPOLIA_EXPLORER_BASE,
    SEPOLIA_NETWORK_NAME,
)
from database.database import (
    get_activity_history,
    get_all_evidence,
    get_dashboard_stats,
    get_evidence_by_id,
    get_verification_by_id,
    get_verification_history,
    init_db,
    insert_activity,
    insert_evidence,
    insert_verification,
)

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
STAGING_DIR = os.path.join(BASE_DIR, "instance", "staging")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
QRCODES_DIR = os.path.join(BASE_DIR, "static", "qrcodes")

ALLOWED_EXTENSIONS = {"pdf", "txt", "docx", "jpg", "jpeg", "png", "log"}
EVIDENCE_CATEGORIES = [
    "Server Logs",
    "Network Evidence",
    "Screenshots",
    "Documents",
    "Investigation Reports",
    "Other",
]
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "FLASK_SECRET_KEY", "blockvault-dev-secret-key-change-in-prod"
)
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE_BYTES

for directory in (UPLOAD_DIR, STAGING_DIR, REPORTS_DIR, QRCODES_DIR):
    os.makedirs(directory, exist_ok=True)

init_db()


def utc_now_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def is_allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def compute_sha256_bytes(file_stream) -> str:
    hasher = hashlib.sha256()
    file_stream.seek(0)
    while True:
        chunk = file_stream.read(65536)
        if not chunk:
            break
        hasher.update(chunk)
    file_stream.seek(0)
    return hasher.hexdigest()


def safe_join(base_dir: str, filename: str) -> str:
    """Prevent path traversal by verifying resolved path stays inside base_dir."""
    base_real = os.path.realpath(base_dir)
    target_real = os.path.realpath(os.path.join(base_real, filename))
    if not target_real.startswith(base_real + os.sep):
        raise ValueError("Invalid file path")
    return target_real


def generate_evidence_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = secrets.token_hex(3).upper()
    return f"EV-{stamp}-{suffix}"


def generate_qr_code(evidence_id: str, verify_url: str) -> str:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=3,
    )
    qr.add_data(verify_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")
    filename = f"{secure_filename(evidence_id)}.png"
    full_path = safe_join(QRCODES_DIR, filename)
    img.save(full_path)
    return f"qrcodes/{filename}"


def build_verification_pdf(record: dict) -> str:
    """Generate an official cybersecurity PDF verification report using ReportLab."""
    ver_id = record["verification_id"]
    ev_id = secure_filename(record["evidence_id"])
    pdf_filename = f"BlockVault_Report_{ev_id}_{ver_id}.pdf"
    pdf_path = safe_join(REPORTS_DIR, pdf_filename)

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    styles = getSampleStyleSheet()
    header_title = ParagraphStyle(
        "BVHeaderTitle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=colors.white,
        spaceAfter=2,
    )
    header_sub = ParagraphStyle(
        "BVHeaderSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#38bdf8"),
    )
    header_meta = ParagraphStyle(
        "BVHeaderMeta",
        parent=styles["Normal"],
        fontSize=8.5,
        alignment=2,
        textColor=colors.HexColor("#cbd5e1"),
    )
    section_style = ParagraphStyle(
        "BVSection",
        parent=styles["Heading2"],
        fontSize=11.5,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=12,
        spaceAfter=6,
    )
    mono_style = ParagraphStyle(
        "BVMono",
        parent=styles["Normal"],
        fontName="Courier",
        fontSize=8.2,
        leading=11,
        textColor=colors.HexColor("#0f172a"),
        wordWrap="CJK",
    )
    normal_style = ParagraphStyle(
        "BVNormal",
        parent=styles["Normal"],
        fontSize=9.2,
        leading=12,
        textColor=colors.HexColor("#1e293b"),
    )

    status = record["verification_status"]
    is_auth = status == "AUTHENTIC"
    status_color = colors.HexColor("#059669") if is_auth else colors.HexColor("#dc2626")
    status_bg = colors.HexColor("#ecfdf5") if is_auth else colors.HexColor("#fef2f2")

    # Dark Navy Header Banner
    header_tbl = Table(
        [
            [
                [
                    Paragraph("BLOCKVAULT", header_title),
                    Paragraph(
                        "Digital Forensics &amp; Blockchain Evidence Integrity Report",
                        header_sub,
                    ),
                ],
                Paragraph(
                    f"<b>Report ID:</b> #{ver_id}<br/>"
                    f"<b>Generated:</b> {utc_now_str()}<br/>"
                    f"<b>Network:</b> Sepolia Testnet",
                    header_meta,
                ),
            ]
        ],
        colWidths=[115 * mm, 63 * mm],
    )
    header_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0f172a")),
                ("LINEBELOW", (0, 0), (-1, -1), 3, colors.HexColor("#38bdf8")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )

    banner_title = "VERIFICATION STATUS: AUTHENTIC" if is_auth else "VERIFICATION STATUS: TAMPERED"
    banner_desc = (
        "Cryptographic SHA-256 digest of the submitted file matches the immutable Ethereum Sepolia record."
        if is_auth
        else "WARNING: Submitted file SHA-256 digest DOES NOT match the blockchain anchor. File may have been altered."
    )
    banner_tbl = Table(
        [
            [
                Paragraph(
                    f"<font color='{status_color.hexval()}'><b>{banner_title}</b></font><br/>"
                    f"{banner_desc}",
                    normal_style,
                )
            ]
        ],
        colWidths=[178 * mm],
    )
    banner_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), status_bg),
                ("BOX", (0, 0), (-1, -1), 1.4, status_color),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )

    rows = [
        ["Project Name", Paragraph("BlockVault — Digital Evidence Integrity System", normal_style)],
        ["Evidence ID", Paragraph(str(record["evidence_id"]), mono_style)],
        ["Original Filename", Paragraph(str(record.get("filename") or "N/A"), normal_style)],
        ["File Category", Paragraph(str(record.get("category") or "N/A"), normal_style)],
        ["Verification Timestamp", Paragraph(str(record["verification_timestamp"]), normal_style)],
        ["Blockchain Network", Paragraph(str(record.get("blockchain_network") or SEPOLIA_NETWORK_NAME), normal_style)],
        ["Smart Contract", Paragraph(str(CONTRACT_ADDRESS), mono_style)],
        ["Investigator Wallet", Paragraph(str(record.get("investigator_wallet") or record.get("wallet_address") or "N/A"), mono_style)],
        ["Verifier Wallet", Paragraph(str(record.get("wallet_address") or "N/A"), mono_style)],
        ["Registration Tx Hash", Paragraph(str(record.get("reg_tx_hash") or "N/A"), mono_style)],
        ["Verification Tx Hash", Paragraph(str(record.get("transaction_hash") or "Off-chain view verification"), mono_style)],
    ]

    details_tbl = Table(rows, colWidths=[48 * mm, 130 * mm])
    details_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e2e8f0")),
                ("ROWBACKGROUNDS", (1, 0), (1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (0, -1), 8.8),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#0f172a")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )

    hash_rows = [
        ["Original Blockchain Hash (SHA-256)", Paragraph(str(record["original_hash"]), mono_style)],
        ["Submitted File Hash (SHA-256)", Paragraph(str(record["uploaded_hash"]), mono_style)],
    ]
    hash_tbl = Table(hash_rows, colWidths=[58 * mm, 120 * mm])
    hash_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.white),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (0, -1), 8.5),
                ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#f1f5f9")),
                ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#94a3b8")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )

    elements = [
        header_tbl,
        Spacer(1, 10),
        banner_tbl,
        Paragraph("1. Evidence &amp; Blockchain Metadata", section_style),
        details_tbl,
        Paragraph("2. Cryptographic Hash Comparison", section_style),
        hash_tbl,
        Spacer(1, 14),
        Paragraph(
            "Certified by BlockVault Forensics Platform • Verify on Sepolia Etherscan: "
            f"{SEPOLIA_EXPLORER_BASE}/address/{CONTRACT_ADDRESS}",
            ParagraphStyle(
                "BVFooter",
                parent=styles["Normal"],
                fontSize=8,
                textColor=colors.HexColor("#64748b"),
            ),
        ),
    ]

    doc.build(elements)
    return pdf_path


def get_active_wallet() -> str:
    return str(session.get("wallet_address", "")).strip().lower()


@app.context_processor
def inject_blockchain_config():
    return {
        "contract_address": CONTRACT_ADDRESS,
        "contract_abi": CONTRACT_ABI,
        "sepolia_chain_id_dec": SEPOLIA_CHAIN_ID_DEC,
        "sepolia_chain_id_hex": SEPOLIA_CHAIN_ID_HEX,
        "sepolia_network_name": SEPOLIA_NETWORK_NAME,
        "sepolia_explorer_base": SEPOLIA_EXPLORER_BASE,
        "evidence_categories": EVIDENCE_CATEGORIES,
        "active_wallet": get_active_wallet(),
    }


@app.errorhandler(413)
def file_too_large(_err):
    return jsonify({"error": "File exceeds the 15 MB maximum upload limit."}), 413


# ==========================================
# PAGE ROUTES
# ==========================================
@app.route("/")
def dashboard():
    wallet = get_active_wallet()
    stats = get_dashboard_stats(wallet)
    recent_evidence = get_all_evidence(wallet)[:5]
    recent_activities = get_activity_history(wallet, limit=8)
    return render_template(
        "dashboard.html",
        stats=stats,
        recent_evidence=recent_evidence,
        recent_activities=recent_activities,
        active_page="dashboard",
    )


@app.route("/upload")
def upload_page():
    return render_template("upload.html", active_page="upload")


@app.route("/verify")
def verify_page():
    prefill_id = request.args.get("evidence_id", "").strip()
    return render_template(
        "verify.html", active_page="verify", prefill_id=prefill_id
    )


@app.route("/records")
def records_page():
    wallet = get_active_wallet()
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "All").strip()
    records = get_all_evidence(wallet, search=search, category=category)
    return render_template(
        "records.html",
        records=records,
        search=search,
        selected_category=category,
        active_page="records",
    )


@app.route("/history")
def history_page():
    wallet = get_active_wallet()
    activities = get_activity_history(wallet, limit=100)
    verifications = get_verification_history(wallet, limit=100)
    return render_template(
        "history.html",
        activities=activities,
        verifications=verifications,
        active_page="history",
    )


@app.route("/reports")
def reports_page():
    wallet = get_active_wallet()
    verifications = get_verification_history(wallet, limit=100)
    return render_template(
        "reports.html", verifications=verifications, active_page="reports"
    )


@app.route("/wallet")
def wallet_page():
    wallet = get_active_wallet()
    stats = get_dashboard_stats(wallet)
    return render_template(
        "wallet.html", stats=stats, active_page="wallet"
    )


# ==========================================
# API ROUTES
# ==========================================
@app.route("/api/set-wallet", methods=["POST"])
def api_set_wallet():
    """Bind the active MetaMask wallet to the user's Flask session for per-wallet isolation."""
    data = request.get_json(silent=True) or {}
    wallet = str(data.get("wallet_address", "")).strip()
    if wallet and not re.fullmatch(r"0x[0-9a-fA-F]{40}", wallet):
        return jsonify({"error": "Invalid wallet address."}), 400
    prev = get_active_wallet()
    new_val = wallet.lower() if wallet else ""
    session["wallet_address"] = new_val
    return jsonify({"wallet_address": new_val, "changed": prev != new_val})
@app.route("/api/prepare-upload", methods=["POST"])
def api_prepare_upload():
    """Validate uploaded file, compute SHA-256 hash, stage file, and generate Evidence ID."""
    if "file" not in request.files:
        return jsonify({"error": "No file was provided."}), 400

    file = request.files["file"]
    if not file or not file.filename:
        return jsonify({"error": "No file selected."}), 400

    original_filename = secure_filename(file.filename)
    if not original_filename or not is_allowed_file(original_filename):
        return (
            jsonify(
                {
                    "error": "Unsupported file type. Allowed: PDF, TXT, DOCX, JPG, JPEG, PNG, LOG."
                }
            ),
            400,
        )

    file_hash = compute_sha256_bytes(file.stream)
    file.stream.seek(0, os.SEEK_END)
    file_size = file.stream.tell()
    file.stream.seek(0)

    if file_size == 0:
        return jsonify({"error": "Uploaded file is empty."}), 400
    if file_size > MAX_FILE_SIZE_BYTES:
        return jsonify({"error": "File exceeds 15 MB limit."}), 400

    evidence_id = generate_evidence_id()
    staging_token = f"{evidence_id}_{secrets.token_hex(4)}_{original_filename}"
    staged_path = safe_join(STAGING_DIR, staging_token)
    file.save(staged_path)

    return jsonify(
        {
            "evidence_id": evidence_id,
            "filename": original_filename,
            "file_size": file_size,
            "file_hash": file_hash,
            "staging_token": staging_token,
        }
    )


@app.route("/api/register-evidence", methods=["POST"])
def api_register_evidence():
    """
    Finalize off-chain storage & SQLite record ONLY AFTER the MetaMask
    blockchain registration transaction has succeeded.
    """
    data = request.get_json(silent=True) or {}
    evidence_id = str(data.get("evidence_id", "")).strip()
    filename = secure_filename(str(data.get("filename", "")).strip())
    file_hash = str(data.get("file_hash", "")).strip().lower()
    category = str(data.get("category", "")).strip()
    description = str(data.get("description", "")).strip()
    wallet_address = str(data.get("wallet_address", "")).strip()
    tx_hash = str(data.get("transaction_hash", "")).strip()
    staging_token = secure_filename(str(data.get("staging_token", "")).strip())
    file_size = int(data.get("file_size", 0) or 0)

    if not evidence_id or not filename or not tx_hash or not wallet_address:
        return jsonify({"error": "Missing required registration fields."}), 400
    if not re.fullmatch(r"[0-9a-f]{64}", file_hash):
        return jsonify({"error": "Invalid SHA-256 hash format."}), 400
    if not re.fullmatch(r"0x[0-9a-fA-F]{64}", tx_hash):
        return jsonify({"error": "Invalid Ethereum transaction hash."}), 400
    if category not in EVIDENCE_CATEGORIES:
        return jsonify({"error": "Invalid evidence category."}), 400
    if get_evidence_by_id(evidence_id):
        return jsonify({"error": "Evidence ID already exists in database."}), 409

    staged_path = safe_join(STAGING_DIR, staging_token)
    if not os.path.isfile(staged_path):
        return jsonify({"error": "Staged evidence file not found. Please re-upload."}), 400

    final_filename = f"{secure_filename(evidence_id)}_{filename}"
    final_path = safe_join(UPLOAD_DIR, final_filename)
    shutil.move(staged_path, final_path)

    verify_url = f"{request.host_url.rstrip('/')}/verify?evidence_id={evidence_id}"
    qr_rel_path = generate_qr_code(evidence_id, verify_url)
    timestamp = utc_now_str()

    insert_evidence(
        {
            "evidence_id": evidence_id,
            "filename": filename,
            "file_path": f"uploads/{final_filename}",
            "file_hash": file_hash,
            "category": category,
            "description": description,
            "file_size": file_size,
            "registration_timestamp": timestamp,
            "wallet_address": wallet_address,
            "transaction_hash": tx_hash,
            "blockchain_network": SEPOLIA_NETWORK_NAME,
            "qr_path": qr_rel_path,
        }
    )

    insert_activity(
        "EVIDENCE_REGISTERED",
        evidence_id,
        timestamp,
        f"Registered '{filename}' ({category}) on Sepolia. Tx: {tx_hash[:14]}...",
        wallet_address=wallet_address,
    )

    return jsonify(
        {
            "status": "success",
            "evidence_id": evidence_id,
            "qr_path": qr_rel_path,
            "registration_timestamp": timestamp,
        }
    )


@app.route("/api/hash-file", methods=["POST"])
def api_hash_file():
    """Compute SHA-256 hash of a file uploaded for integrity verification."""
    if "file" not in request.files:
        return jsonify({"error": "No file provided for verification."}), 400

    file = request.files["file"]
    if not file or not file.filename:
        return jsonify({"error": "No file selected."}), 400

    safe_name = secure_filename(file.filename)
    if not safe_name or not is_allowed_file(safe_name):
        return (
            jsonify(
                {
                    "error": "Unsupported file type. Allowed: PDF, TXT, DOCX, JPG, JPEG, PNG, LOG."
                }
            ),
            400,
        )

    file_hash = compute_sha256_bytes(file.stream)
    return jsonify({"filename": safe_name, "file_hash": file_hash})


@app.route("/api/record-verification", methods=["POST"])
def api_record_verification():
    """Save a verification attempt (AUTHENTIC or TAMPERED) to SQLite."""
    data = request.get_json(silent=True) or {}
    evidence_id = str(data.get("evidence_id", "")).strip()
    uploaded_hash = str(data.get("uploaded_hash", "")).strip().lower()
    original_hash = str(data.get("original_hash", "")).strip().lower()
    status = str(data.get("verification_status", "")).strip().upper()
    wallet_address = str(data.get("wallet_address", "")).strip()
    tx_hash = str(data.get("transaction_hash", "")).strip()

    if not evidence_id or status not in ("AUTHENTIC", "TAMPERED"):
        return jsonify({"error": "Invalid verification payload."}), 400
    if not re.fullmatch(r"[0-9a-f]{64}", uploaded_hash) or not re.fullmatch(
        r"[0-9a-f]{64}", original_hash
    ):
        return jsonify({"error": "Invalid SHA-256 hash format."}), 400

    timestamp = utc_now_str()
    ver_id = insert_verification(
        {
            "evidence_id": evidence_id,
            "uploaded_hash": uploaded_hash,
            "original_hash": original_hash,
            "verification_status": status,
            "verification_timestamp": timestamp,
            "wallet_address": wallet_address,
            "transaction_hash": tx_hash,
        }
    )

    activity_type = (
        "VERIFICATION_AUTHENTIC" if status == "AUTHENTIC" else "VERIFICATION_TAMPERED"
    )
    insert_activity(
        activity_type,
        evidence_id,
        timestamp,
        f"Integrity verification result: {status}.",
        wallet_address=wallet_address,
    )

    return jsonify(
        {
            "verification_id": ver_id,
            "report_url": f"/reports/download/{ver_id}",
            "verification_timestamp": timestamp,
        }
    )


@app.route("/api/evidence/<evidence_id>", methods=["GET"])
def api_get_evidence(evidence_id: str):
    rec = get_evidence_by_id(evidence_id.strip())
    if not rec:
        return jsonify({"error": "Evidence record not found locally."}), 404
    return jsonify(rec)


@app.route("/reports/download/<int:verification_id>", methods=["GET"])
def download_report(verification_id: int):
    record = get_verification_by_id(verification_id)
    if not record:
        abort(404, description="Verification record not found.")
    pdf_path = build_verification_pdf(record)
    return send_file(
        pdf_path,
        as_attachment=True,
        download_name=os.path.basename(pdf_path),
        mimetype="application/pdf",
    )


if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_DEBUG", "False").lower() == "true"
    app.run(host="127.0.0.1", port=5000, debug=debug_mode)
