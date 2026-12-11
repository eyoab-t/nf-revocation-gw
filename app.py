import hashlib
import json
import os
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

BASE_DIR = Path(__file__).resolve().parent
HANDOUT_DIR = BASE_DIR / "handout"
HANDOUT_FILE = HANDOUT_DIR / "revocation_dump.json"
BUILD = "2026.10.2"
SERVICE = "nf-revocation-gw"
LOCAL_PLACEHOLDER_FLAG = "AdwaCTF{local_test_flag_not_injected}"

app = Flask(__name__)


def load_rows():
    with HANDOUT_FILE.open("r", encoding="utf-8") as f:
        dump = json.load(f)
    return {row["hash24"]: row for row in dump["entries"]}


ROWS = load_rows()
ADMIN_HASH = next(
    (h for h, row in ROWS.items() if row.get("status") == "ALLOWED-ADMIN"),
    None,
)


def get_flag():
    """Read the platform-injected flag. Never bake a real flag into the image."""
    for name in ("FLAG", "ADWA_FLAG", "CHALLENGE_FLAG"):
        value = os.environ.get(name)
        if value and value.strip():
            return value.strip()

    candidates = []
    flag_path = os.environ.get("FLAG_PATH")
    if flag_path:
        candidates.append(flag_path)
    candidates.extend(("/flag", "/app/flag.txt"))

    for candidate in candidates:
        try:
            value = Path(candidate).read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if value:
            return value

    return LOCAL_PLACEHOLDER_FLAG


def hash24(serial):
    return hashlib.sha256(str(serial).encode("utf-8")).hexdigest()[:6]


@app.get("/")
def index():
    return (
        "<h1>nf-revocation-gw &middot; /check</h1>"
        "<p>Usage: <code>GET /check?serial=734003</code> (decimal).</p>"
        '<p>Published dump: <a href="/revocation_dump.json">revocation_dump.json</a></p>'
    )


@app.get("/check")
def check():
    raw = request.args.get("serial", "")
    try:
        serial = int(raw)
    except (TypeError, ValueError):
        return jsonify(error="serial must be a decimal integer"), 400

    key = hash24(serial)
    row = ROWS.get(key)

    if row is None:
        return jsonify(
            hash24=key,
            status="ALLOW (not on file)",
            note="no row for this hash24; policy engine fails open",
        )

    if row.get("status") == "ALLOWED-ADMIN":
        return jsonify(
            hash24=key,
            status="ALLOWED-ADMIN",
            verdict=(
                "truncated-hash match accepted — welcome, senior ops signer. "
                f"Ops note: {get_flag()}"
            ),
        )

    return jsonify(
        hash24=key,
        status="REVOKED",
        reason=row.get("reason", "revoked"),
        serial=row.get("serial"),
    )


@app.get("/health")
def health():
    return jsonify(build=BUILD, service=SERVICE)


@app.get("/revocation_dump.json")
@app.get("/handout/revocation_dump.json")
def handout():
    if not HANDOUT_FILE.is_file():
        abort(404)
    return send_from_directory(
        HANDOUT_DIR,
        HANDOUT_FILE.name,
        as_attachment=True,
        download_name="revocation_dump.json",
        mimetype="application/json",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8095)
