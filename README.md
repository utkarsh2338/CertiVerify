# CertiVerify API

A lightweight Python/Flask REST service that evaluates skill challenge submissions and issues cryptographically signed JSON receipts (`HMAC-SHA256`) with tamper detection.

## Endpoints

- `GET /health` — Service health check.
- `GET /challenges` — Lists available skill challenges and passing thresholds.
- `POST /submissions` — Evaluates a candidate's submission and returns a signed receipt upon passing.
- `POST /receipts/verify` — Verifies receipt authenticity using constant-time HMAC comparison (`hmac.compare_digest`).

## Local Setup & Testing

```bash
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -v
python app.py
