import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"


def test_submission_validation_error(client):
    res = client.post("/submissions", json={"candidate": "Utkarsh"})
    assert res.status_code == 400
    assert "error" in res.get_json()


def test_unknown_challenge_returns_404(client):
    res = client.post("/submissions", json={
        "candidate": "Utkarsh",
        "challenge_id": "non-existent",
        "answer": "some answer",
    })
    assert res.status_code == 404


def test_passing_submission_issues_verifiable_receipt(client):
    submit_res = client.post("/submissions", json={
        "candidate": "Utkarsh Shukla",
        "challenge_id": "py-api-101",
        "answer": "Return status ok with HTTP 200 JSON response",
    })
    assert submit_res.status_code == 201
    body = submit_res.get_json()
    assert body["passed"] is True
    receipt = body["receipt"]
    assert "signature" in receipt

    # Verify authentic receipt
    verify_res = client.post("/receipts/verify", json=receipt)
    assert verify_res.status_code == 200
    assert verify_res.get_json()["valid"] is True


def test_tampered_receipt_fails_verification(client):
    submit_res = client.post("/submissions", json={
        "candidate": "Utkarsh Shukla",
        "challenge_id": "py-api-101",
        "answer": "Return status ok with HTTP 200 JSON response",
    })
    receipt = submit_res.get_json()["receipt"]

    # Tamper with score after signing (original score was 100)
    tampered = {**receipt, "score": 99}
    verify_res = client.post("/receipts/verify", json=tampered)
    assert verify_res.status_code == 401
    assert verify_res.get_json()["valid"] is False