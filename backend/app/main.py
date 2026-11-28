"""Serveur Proof of Human Work : API + pages web.

Lancer :  python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000

Parcours d'une tâche
1. Le client envoie un lot de textes           POST /api/batches
2. L'IA classe tout et note sa confiance       (ai_router.classify)
3. Confiance trop basse -> file d'attente humaine
4. Un travailleur répond                       POST /api/tasks/{id}/answer
   -> reçu signé hors chaîne, immédiat         (kaspa_pay.sign_receipt)
5. Solde dû >= seuil -> UN paiement on-chain   (kaspa_pay.payout), IDs de tâches dans le payload
6. Le nœud notifie "pending" puis "maturity"   -> poussés au navigateur par SSE (/api/events)

L'état est gardé en mémoire : redémarrer le serveur remet tout à zéro (suffisant pour la démo).
"""
import asyncio
import io
import json
import logging
import secrets
import socket
import time
from contextlib import asynccontextmanager
from typing import Optional

import segno
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import ai_router, config, quality
from .kaspa_pay import KaspaPay, new_keypair, storage_mass_table

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
log = logging.getLogger("pohw")

TASKS: dict[str, dict] = {}
WORKERS: dict[str, dict] = {}
PAYOUTS: dict[str, dict] = {}        # txid -> paiement
EARLY_EVENTS: dict[str, list] = {}   # événements reçus avant que submit() ait rendu la main
SUBSCRIBERS: set[asyncio.Queue] = set()
kaspa: Optional[KaspaPay] = None

DEMO_REVIEWS = [
    "Great product, fast delivery, I recommend it.",
    "Terrible, it broke after one day. I want a refund.",
    "Oh great, another charger that lasts exactly one week. Thanks a lot.",
    "Excellent quality and the support team was awesome.",
    "It works, but the battery is kind of slow to charge.",
    "Worst purchase ever, useless and late.",
    "Yeah, sure, 'premium' quality. My cat could build a better one.",
    "Perfect, exactly what I needed. Love it.",
    "Not what I expected.",
    "Good price. The box was damaged though, and I am still waiting for an answer.",
    "Bof. Ça fait le taf, sans plus.",
    "Amazing sound, I am happy with it.",
]


# ---------------------------------------------------------------- temps réel (SSE)
def emit(event: str, **data) -> None:
    msg = json.dumps({"event": event, "t": time.time(), **data}, default=str)
    for q in list(SUBSCRIBERS):
        q.put_nowait(msg)


def on_chain_event(etype: str, txid: str, record: dict) -> None:
    """Appelé par kaspa_pay quand le nœud signale un UTXO reçu par un travailleur."""
    p = PAYOUTS.get(txid)
    if p is None:
        EARLY_EVENTS.setdefault(txid, []).append((etype, time.time()))
        return
    _apply_chain_event(p, etype, time.time())


def _apply_chain_event(p: dict, etype: str, at: float) -> None:
    if etype == "pending" and p["status"] == "submitted":
        p["status"], p["pending_after_s"] = "pending", round(at - p["submitted_at"], 2)
    elif etype == "maturity" and p["status"] != "mature":
        p["status"], p["mature_after_s"] = "mature", round(at - p["submitted_at"], 2)
    elif etype == "reorg":
        p["status"] = "reorg"
    emit("payout", payout=p)


# ---------------------------------------------------------------- démarrage
@asynccontextmanager
async def lifespan(app: FastAPI):
    global kaspa
    if config.TREASURY_PRIVATE_KEY:
        k = KaspaPay(config.NETWORK, config.TREASURY_PRIVATE_KEY, config.KASPA_RPC_URL, on_chain_event)
        try:
            await k.start()
            kaspa = k
            log.info("trésorerie %s", k.address.to_string())
        except Exception:
            log.exception("connexion Kaspa impossible : le serveur tourne HORS CHAÎNE")
    else:
        log.warning("pas de TREASURY_PRIVATE_KEY : le serveur tourne HORS CHAÎNE (aucun paiement)")
    yield
    if kaspa:
        await kaspa.stop()


app = FastAPI(title="Proof of Human Work", lifespan=lifespan)


# ---------------------------------------------------------------- infos
def stats() -> dict:
    real = [t for t in TASKS.values() if not t["gold"]]
    human = [t for t in real if t["status"] != "ai_done"]
    resolved = [t for t in real if t["status"] == "resolved"]
    paid = sum(p["amount_sompi"] for p in PAYOUTS.values())
    owed = sum(w["owed_sompi"] for w in WORKERS.values())
    # Coût humain total (payé + dû + frais réseau), gold questions comprises : c'est le vrai
    # prix du contrôle qualité. Divisé par le nombre de réponses vérifiées par des humains.
    fees = sum(p["fee_sompi"] for p in PAYOUTS.values())
    per_answer = round((paid + owed + fees) / len(resolved)) if resolved else None
    return {"cost_per_verified_answer_sompi": per_answer,
            "tasks": len(real), "ai_only": len(real) - len(human), "sent_to_humans": len(human),
            "resolved_by_humans": len(resolved), "human_answers": sum(len(t["answers"]) for t in real),
            "paid_sompi": paid, "owed_sompi": owed, "payouts": len(PAYOUTS),
            "fees_sompi": sum(p["fee_sompi"] for p in PAYOUTS.values())}


@app.get("/api/info")
async def info(request: Request):
    return {
        "worker_url": worker_url(request),
        "kaspa_enabled": kaspa is not None,
        "network": config.NETWORK,
        "node_url": kaspa.node_url if kaspa else None,
        "treasury_address": kaspa.address.to_string() if kaspa else None,
        "treasury_balance": kaspa.balance() if kaspa else None,
        "reward_sompi": config.REWARD_SOMPI,
        "payout_threshold_sompi": config.PAYOUT_THRESHOLD_SOMPI,
        "humans_per_task": config.HUMANS_PER_TASK,
        "confidence_threshold": config.CONFIDENCE_THRESHOLD,
        "explorer_tx": config.EXPLORER_TX,
        "kip9_storage_mass": storage_mass_table(config.NETWORK),
        "stats": stats(),
    }


# ---------------------------------------------------------------- côté client : lots de tâches
class Batch(BaseModel):
    texts: list[str]


def public_task(t: dict) -> dict:
    return {k: v for k, v in t.items() if k not in ("gold_answer",)}


@app.post("/api/batches")
async def create_batch(batch: Batch):
    """L'IA traite 100 % des tâches ; seules celles où elle doute partent chez les humains."""
    created = []
    for text in (s.strip() for s in batch.texts):
        if not text:
            continue
        ai = await ai_router.classify(text)
        doubt = ai["confidence"] < config.CONFIDENCE_THRESHOLD
        t = {"id": "t" + secrets.token_hex(3), "text": text, "options": ai_router.LABELS,
             "ai_label": ai["label"], "ai_confidence": ai["confidence"], "ai_model": ai["model"],
             "status": "needs_human" if doubt else "ai_done", "gold": False,
             "answers": [], "final": None if doubt else {"answer": ai["label"], "by": "ai"}}
        TASKS[t["id"]] = t
        created.append(public_task(t))
    emit("tasks", stats=stats())
    return {"tasks": created, "stats": stats()}


@app.post("/api/demo/seed")
async def seed():
    return await create_batch(Batch(texts=DEMO_REVIEWS))


@app.get("/api/tasks")
async def list_tasks():
    return {"tasks": [public_task(t) for t in TASKS.values() if not t["gold"]], "stats": stats()}


# ---------------------------------------------------------------- côté travailleur
class NewWorker(BaseModel):
    address: Optional[str] = None


def public_worker(w: dict) -> dict:
    return {**{k: v for k, v in w.items() if k not in ("served", "paying")},
            "reliability": quality.reliability(w["gold_correct"], w["gold_total"]),
            "blocked": quality.is_blocked(w["gold_correct"], w["gold_total"]),
            "payouts": [p for p in PAYOUTS.values() if p["worker_id"] == w["id"]]}


@app.post("/api/workers")
async def create_worker(body: NewWorker):
    """Inscrit un travailleur. Sans adresse fournie, on lui crée un wallet testnet de démo
    (la clé privée lui est renvoyée une seule fois et n'est pas conservée par le serveur)."""
    private_key = None
    address = (body.address or "").strip()
    if address:
        if not address.startswith("kaspatest:"):
            raise HTTPException(400, "Adresse testnet attendue (kaspatest:...)")
    else:
        kp = new_keypair(config.NETWORK)
        address, private_key = kp["address"], kp["private_key"]
    w = {"id": "w" + secrets.token_hex(3), "address": address, "owed_sompi": 0, "paid_sompi": 0,
         "unpaid_task_ids": [], "receipts": [], "gold_total": 0, "gold_correct": 0,
         "answered": 0, "suspicious": 0, "served": 0, "paying": False}
    WORKERS[w["id"]] = w
    if kaspa:
        try:
            await kaspa.watch(address)
        except Exception as e:
            del WORKERS[w["id"]]
            raise HTTPException(400, f"Adresse refusée par le nœud : {e}")
    return {"worker": public_worker(w), "private_key": private_key}


def _worker(worker_id: str) -> dict:
    w = WORKERS.get(worker_id)
    if not w:
        raise HTTPException(404, "Travailleur inconnu")
    return w


@app.get("/api/workers/{worker_id}")
async def get_worker(worker_id: str):
    return {"worker": public_worker(_worker(worker_id))}


@app.get("/api/workers/{worker_id}/next")
async def next_task(worker_id: str):
    """Sert la prochaine tâche. Une sur GOLD_EVERY est une gold question (invisible pour lui)."""
    w = _worker(worker_id)
    if quality.is_blocked(w["gold_correct"], w["gold_total"]):
        return {"task": None, "reason": "blocked"}
    w["served"] += 1
    if w["served"] % quality.GOLD_EVERY == 0:
        g = quality.GOLD_QUESTIONS[(w["gold_total"]) % len(quality.GOLD_QUESTIONS)]
        t = {"id": "t" + secrets.token_hex(3), "text": g["text"], "options": ai_router.LABELS,
             "status": "needs_human", "gold": True, "gold_answer": g["answer"], "answers": [],
             "final": None, "only_for": w["id"]}
        TASKS[t["id"]] = t
        return {"task": {"id": t["id"], "text": t["text"], "options": t["options"]}}
    for t in TASKS.values():
        if (t["status"] == "needs_human" and not t["gold"]
                and all(a["worker_id"] != w["id"] for a in t["answers"])):
            return {"task": {"id": t["id"], "text": t["text"], "options": t["options"]}}
    return {"task": None, "reason": "empty"}


class Answer(BaseModel):
    worker_id: str
    answer: str
    elapsed_ms: int = 0


@app.post("/api/tasks/{task_id}/answer")
async def answer_task(task_id: str, body: Answer):
    w = _worker(body.worker_id)
    t = TASKS.get(task_id)
    if not t or t["status"] != "needs_human":
        raise HTTPException(404, "Tâche indisponible")
    if body.answer not in t["options"]:
        raise HTTPException(400, "Réponse invalide")
    if any(a["worker_id"] == w["id"] for a in t["answers"]) or t.get("only_for", w["id"]) != w["id"]:
        raise HTTPException(409, "Déjà répondu")

    suspicious = quality.is_suspicious(body.elapsed_ms)
    w["answered"] += 1
    w["suspicious"] += suspicious
    t["answers"].append({"worker_id": w["id"], "answer": body.answer, "elapsed_ms": body.elapsed_ms,
                         "weight": quality.reliability(w["gold_correct"], w["gold_total"])})

    earned = True
    if t["gold"]:
        correct = body.answer == t["gold_answer"]
        w["gold_total"] += 1
        w["gold_correct"] += correct
        t["status"] = "resolved"
        earned = correct                      # une gold ratée n'est pas payée
    elif len(t["answers"]) >= config.HUMANS_PER_TASK:
        t["final"] = {**quality.consensus(t["answers"]), "by": "humans"}
        t["status"] = "resolved"
    if suspicious:
        earned = False                        # réponse trop rapide pour avoir lu

    receipt = None
    if earned:
        w["owed_sompi"] += config.REWARD_SOMPI
        w["unpaid_task_ids"].append(t["id"])
        body_r = {"v": 1, "task": t["id"], "worker": w["id"], "address": w["address"],
                  "amount_sompi": config.REWARD_SOMPI, "ts": int(time.time())}
        receipt = kaspa.sign_receipt(body_r) if kaspa else {"message": json.dumps(body_r), "signature": None}
        w["receipts"].append(receipt)

    emit("answer", worker_id=w["id"], task=None if t["gold"] else public_task(t), stats=stats())
    if kaspa and w["owed_sompi"] >= config.PAYOUT_THRESHOLD_SOMPI and not w["paying"]:
        asyncio.create_task(do_payout(w))
    return {"earned": earned, "receipt": receipt, "worker": public_worker(w)}


async def do_payout(w: dict) -> None:
    """Paiement on-chain groupé : toutes les tâches dues à ce travailleur en UNE transaction."""
    w["paying"] = True
    amount, task_ids = w["owed_sompi"], list(w["unpaid_task_ids"])
    w["owed_sompi"], w["unpaid_task_ids"] = 0, []
    # Payload lisible dans l'explorateur : préfixe du protocole + travailleur + tâches payées.
    payload = ("pohw:1:" + json.dumps({"w": w["id"], "t": task_ids}, separators=(",", ":"))).encode()
    try:
        res = await kaspa.payout(w["address"], amount, payload)
    except Exception as e:
        log.exception("paiement échoué")
        w["owed_sompi"] += amount                 # rien n'est perdu : on remet le solde dû
        w["unpaid_task_ids"] = task_ids + w["unpaid_task_ids"]
        emit("payout_error", worker_id=w["id"], error=str(e))
        return
    finally:
        w["paying"] = False
    w["paid_sompi"] += amount
    p = {"txid": res["txid"], "worker_id": w["id"], "address": w["address"], "amount_sompi": amount,
         "task_ids": task_ids, "payload": payload.decode(), "fee_sompi": res["fee_sompi"],
         "mass": res["mass"], "status": "submitted", "submitted_at": res["submitted_at"],
         "pending_after_s": None, "mature_after_s": None,
         "explorer": config.EXPLORER_TX + res["txid"]}
    PAYOUTS[p["txid"]] = p
    emit("payout", payout=p, stats=stats())
    for etype, at in EARLY_EVENTS.pop(p["txid"], []):
        _apply_chain_event(p, etype, at)


# ---------------------------------------------------------------- vérification / debug
class ReceiptCheck(BaseModel):
    message: str
    signature: str


@app.post("/api/receipts/verify")
async def verify_receipt(body: ReceiptCheck):
    if not kaspa:
        raise HTTPException(503, "Kaspa hors ligne")
    return {"valid": kaspa.verify_receipt(body.message, body.signature)}


@app.get("/api/payouts")
async def list_payouts():
    return {"payouts": list(PAYOUTS.values())}


@app.get("/api/debug/kaspa-events")
async def raw_events():
    """Événements bruts reçus du nœud (pour montrer au jury ce que renvoie le SDK)."""
    return {"events": list(kaspa.raw_events) if kaspa else []}


@app.get("/api/events")
async def events(request: Request):
    q: asyncio.Queue = asyncio.Queue()
    SUBSCRIBERS.add(q)

    async def stream():
        try:
            yield ": connected\n\n"
            while not await request.is_disconnected():
                try:
                    yield f"data: {await asyncio.wait_for(q.get(), 15)}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            SUBSCRIBERS.discard(q)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


def lan_ip() -> str:
    """Adresse IP locale du PC (celle que voit un téléphone sur le même wifi). Aucun paquet n'est envoyé."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def worker_url(request: Request) -> str:
    """URL de la page travailleur à mettre dans le QR code.

    Priorité : PUBLIC_URL du .env (tunnel, etc.). Sinon l'adresse de la requête, en remplaçant
    localhost par l'IP locale du PC : un téléphone ne peut pas ouvrir "localhost".
    """
    if config.PUBLIC_URL:
        return config.PUBLIC_URL + "/worker.html"
    url = request.base_url
    host = lan_ip() if url.hostname in ("localhost", "127.0.0.1") else url.hostname
    port = f":{url.port}" if url.port else ""
    return f"{url.scheme}://{host}{port}/worker.html"


@app.get("/qr.svg")
async def qr(request: Request):
    buf = io.BytesIO()
    segno.make(worker_url(request), error="m").save(buf, kind="svg", scale=8, border=2)
    return Response(buf.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


app.mount("/", StaticFiles(directory=config.FRONTEND_DIR, html=True), name="frontend")
