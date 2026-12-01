import hashlib
import hmac
import json
import os
import time
import uuid
from flask import Flask, jsonify, request

app = Flask(__name__)

# Secret key for signing receipts (use env var in production)
SIGNING_SECRET = os.environ.get("RECEIPT_SECRET", "dev-secret-key-change-in-prod").encode()

# In-memory store for challenges and issued receipts
CHALLENGES = {
    "py-api-101": {
        "title": "Build a JSON Healthcheck Endpoint",
        "expected_keywords": ["status", "ok", "200"],
        "passing_score": 80,
    },
    "py-git-102": {
        "title": "Resolve Merge Conflict & Squash Commits",
        "expected_keywords": ["git rebase", "git status", "commit"],
        "passing_score": 75,
    },
}
RECEIPTS = {}


def generate_signature(payload: dict) -> str:
    """Create an HMAC-SHA256 signature over canonical JSON payload."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hmac.new(SIGNING_SECRET, canonical, hashlib.sha256).hexdigest()


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "certiverify-api"}), 200


@app.get("/challenges")
def list_challenges():
    return jsonify({"challenges": CHALLENGES}), 200


@app.post("/submissions")
def submit_challenge():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid or missing JSON body"}), 400

    candidate = str(data.get("candidate", "")).strip()
    challenge_id = str(data.get("challenge_id", "")).strip()
    answer = str(data.get("answer", "")).strip().lower()

    if not candidate or not challenge_id or not answer:
        return jsonify({"error": "Fields 'candidate', 'challenge_id', and 'answer' are required"}), 400

    challenge = CHALLENGES.get(challenge_id)
    if not challenge:
        return jsonify({"error": f"Unknown challenge_id: {challenge_id}"}), 404

    # Deterministic keyword-based scoring
    keywords = challenge["expected_keywords"]
    matched = sum(1 for kw in keywords if kw.lower() in answer)
    score = round((matched / len(keywords)) * 100)
    passed = score >= challenge["passing_score"]

    if not passed:
        return jsonify({
            "passed": False,
            "score": score,
            "required_score": challenge["passing_score"],
            "message": "Submission did not meet passing threshold.",
        }), 200

    receipt_payload = {
        "receipt_id": str(uuid.uuid4()),
        "candidate": candidate,
        "challenge_id": challenge_id,
        "score": score,
        "issued_at": int(time.time()),
    }
    signature = generate_signature(receipt_payload)
    signed_receipt = {**receipt_payload, "signature": signature}
    RECEIPTS[receipt_payload["receipt_id"]] = signed_receipt

    return jsonify({"passed": True, "receipt": signed_receipt}), 201


@app.post("/receipts/verify")
def verify_receipt():
    data = request.get_json(silent=True)
    if not data or "signature" not in data:
        return jsonify({"valid": False, "error": "Missing receipt payload or signature"}), 400

    provided_sig = str(data["signature"])
    payload = {k: v for k, v in data.items() if k != "signature"}
    expected_sig = generate_signature(payload)

    is_valid = hmac.compare_digest(provided_sig, expected_sig)
    status_code = 200 if is_valid else 401
    return jsonify({"valid": is_valid, "receipt_id": payload.get("receipt_id")}), status_code


if __name__ == "__main__":
    app.run(debug=True, port=5000)