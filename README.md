# Proof of Human Work

**AI does the work. When it doubts, it routes the task to real humans, paid in seconds on Kaspa.**

Built for the *Build AI on Kaspa* hackathon (EPITA, 28 Nov 2026) by Evann, Omar and Clément.

> We don't use AI to check humans. We use humans to check AI.

## How it works

1. A developer submits a batch of tasks (here: customer reviews to classify).
2. The AI answers **all** of them and scores its own confidence.
3. Only the low-confidence tasks go to humans, who join by scanning a QR code.
4. Each validated answer gives the worker a **signed off-chain receipt**, instantly.
5. When a worker's balance reaches a threshold, **one on-chain Kaspa payment** settles all
   their tasks, with the **task IDs in the transaction payload**.
6. The worker's screen shows the payment going `pending` (seen) then `mature` (spendable).

Quality control: hidden gold questions, a per-worker reliability score, reliability-weighted
consensus, and a minimum reading time.

## Why this is designed for Kaspa

- **Native L1 payments**: no token, no smart contract, just KAS.
- **KIP-9 aware settlement**: storage mass is inversely proportional to the output amount.
  Measured with the SDK (`calculate_storage_mass`, testnet-10, standard limit 100 000):

  | Output | Storage mass | |
  |---|---|---|
  | 0.01 KAS | 1 000 000 | over the limit |
  | 0.1 KAS | 100 000 | at the limit |
  | 0.2 KAS | 50 000 | ok |
  | 1 KAS | ~10 000 | ok |

  So we never send one tiny output per task: receipts are off-chain, settlement is batched
  per worker. Ten 1-KAS outputs in one transaction also exceed the limit, which is why we
  settle **per worker**, not in one big multi-worker transaction.
- **Payload as proof of work**: the payment itself records which tasks it pays for.
- **DAA maturity made visible**: `pending` then `maturity` events from `UtxoProcessor`.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m backend.scripts.make_wallet     # creates .env with a testnet treasury key, prints its address
# fund that address with testnet KAS, then:
python -m backend.scripts.send_test       # one real payment + raw pending/maturity events
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

Open http://localhost:8000 (client dashboard). Workers open `/worker.html` (QR code on the dashboard).
Without a treasury key the server still runs in **off-chain mode** (no payment), useful for UI and AI work.

## Layout

| Path | What | Owner |
|---|---|---|
| `backend/app/kaspa_pay.py` | Kaspa SDK: node connection, receipts, batched payout with payload, pending/maturity tracking, KIP-9 table | Omar |
| `backend/app/ai_router.py` | AI answer + confidence (currently a lexicon baseline, to be replaced by the real model) | Evann |
| `backend/app/quality.py` | Gold questions, reliability score, weighted consensus, anti-bot | Evann |
| `backend/app/main.py` | HTTP API, task flow, live events (SSE) | Omar |
| `frontend/` | Client dashboard and mobile worker page (plain HTML/JS, no build step) | Clément |
| `docs/HANDOFF.md` | Team notes (French): status, who does what, how to resume on another PC | all |

Stack: Python 3, official `kaspa` SDK 2.1.0, FastAPI. Network: Kaspa testnet-10.
