"""Serveur Proof of Human Work : API + pages web.

Lancer :  python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000

La cascade (une tâche s'arrête à l'étage le moins cher qui donne une réponse fiable)
    étage 0 : 2 modèles bon marché d'accord            -> ai_router (Evann)
    étage 1 : arbitre IA stable au test d'inversion     -> ai_router (Evann)
    étage 2 : foule, vote pondéré par la fiabilité      -> ici + quality.py
    étage 3 : experts PROUVÉS par les gold questions    -> ici + quality.py

Parcours d'une tâche envoyée aux humains
1. Un travailleur répond                       POST /api/tasks/{id}/answer
   -> reçu signé hors chaîne, immédiat         (kaspa_pay.sign_receipt)
2. Solde dû >= seuil -> UN paiement on-chain   (kaspa_pay.payout)
   avec la RACINE DE MERKLE des reçus payés dans le payload
3. Le nœud notifie "pending" puis "maturity"   -> poussés au navigateur par SSE (/api/events)

Deux sources de tâches, toujours étiquetées dans l'interface :
- "live"     : texte libre passé dans ai_router au moment de la soumission ;
- "scripted" : lot préparé (backend/demo_tasks.json), où les réponses des modèles sont
               écrites à l'avance. Les réponses humaines et les paiements, eux, sont réels.

L'état est gardé en mémoire : redémarrer le serveur remet tout à zéro.
"""
import asyncio
import io
import json
import logging
import secrets
import socket
import time
from collections import deque
from contextlib import asynccontextmanager
from typing import Optional

import segno
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import ai_router, config, merkle, quality, security
from .kaspa_pay import KaspaPay, new_keypair, storage_mass_table

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
log = logging.getLogger("pohw")

TASKS: dict[str, dict] = {}
WORKERS: dict[str, dict] = {}
PAYOUTS: dict[str, dict] = {}        # txid -> paiement
EARLY_EVENTS: dict[str, list] = {}   # événements reçus avant que submit() ait rendu la main
SUBSCRIBERS: set[asyncio.Queue] = set()
SIGNUPS: dict[str, deque] = {}       # IP -> heures des dernières inscriptions (anti-vidage de la trésorerie)
kaspa: Optional[KaspaPay] = None

STAGE_NAMES = {0: "cheap models agree", 1: "AI arbiter", 2: "crowd", 3: "experts"}
REVIEW_QUESTION = "Is this customer review positive, negative or neutral?"

DEMO_REVIEWS = [
    "Great product, fast delivery, I recommend it.",
    "Terrible, it broke after one day. I want a refund.",
    "Oh great, another charger that lasts exactly one week. Thanks a lot.",
    "Excellent quality and the support team was awesome.",
    "It works, but the battery is kind of slow to charge.",
    "Worst purchase ever, useless and late.",
    "Perfect, exactly what I needed. Love it.",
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
    emit("payout", payout=public_payout(p))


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


# ---------------------------------------------------------------- tâches
def new_task(**fields) -> dict:
    t = {"id": "t" + secrets.token_hex(3), "type": "multiple_choice", "tier": "crowd", "context": "",
         "question": "", "options": [], "model_a": None, "model_b": None, "ai_missing": None,
         "note": None, "price_eur": 0.01, "source": "live", "stage": 2, "status": "needs_human",
         "gold": False, "trap": False, "expected": None, "pinned": False, "only_for": None,
         "answers": [], "final": None, "decoy": None, "flash": None}
    t.update(fields)
    t["decoy"] = security.new_decoy(t["options"])   # bouton invisible pour un humain (canari)
    TASKS[t["id"]] = t
    return t


def public_task(t: dict) -> dict:
    """Vue pour le tableau de bord : jamais la bonne réponse, le leurre ni le masque du piège."""
    return {k: v for k, v in t.items() if k not in ("only_for", "expected", "decoy", "flash")}


def worker_view(t: dict) -> dict:
    """Ce que voit le travailleur : ni la réponse attendue, ni l'avis des modèles."""
    return {"id": t["id"], "context": t["context"], "question": t["question"], "options": t["options"],
            "tier": t["tier"], "price_eur": t["price_eur"],
            "alt": t["decoy"],       # leurre, rendu INVISIBLE et inatteignable : seul un bot peut le choisir
            "flash": t["flash"]}     # piège de mémoire : masque 0/1, jamais le mot en clair


def stats() -> dict:
    real = [t for t in TASKS.values() if not t["gold"]]
    by_stage = {s: {"name": STAGE_NAMES[s], "tasks": 0, "resolved": 0} for s in STAGE_NAMES}
    for t in real:
        by_stage[t["stage"]]["tasks"] += 1
        by_stage[t["stage"]]["resolved"] += t["status"] != "needs_human"
    resolved_humans = [t for t in real if t["stage"] >= 2 and t["status"] == "resolved"]
    paid = sum(p["amount_sompi"] for p in PAYOUTS.values())
    owed = sum(w["owed_sompi"] for w in WORKERS.values())
    fees = sum(p["fee_sompi"] for p in PAYOUTS.values())
    # Coût humain total (payé + dû + frais réseau), gold questions comprises : c'est le vrai
    # prix du contrôle qualité. Divisé par le nombre de réponses vérifiées par des humains.
    per_answer = round((paid + owed + fees) / len(resolved_humans)) if resolved_humans else None
    return {"tasks": len(real), "by_stage": by_stage,
            "ai_only": by_stage[0]["tasks"] + by_stage[1]["tasks"],
            "sent_to_humans": by_stage[2]["tasks"] + by_stage[3]["tasks"],
            "resolved_by_humans": len(resolved_humans),
            "human_answers": sum(len(t["answers"]) for t in real),
            "cost_per_verified_answer_sompi": per_answer,
            "paid_sompi": paid, "owed_sompi": owed, "fees_sompi": fees, "payouts": len(PAYOUTS),
            "workers": len(WORKERS), "llm_suspects": sum(llm_suspect(w) for w in WORKERS.values()),
            "withheld_sompi": sum(w["withheld_sompi"] for w in WORKERS.values())}


class Batch(BaseModel):
    texts: list[str]


@app.post("/api/batches")
async def create_batch(batch: Batch):
    """Texte libre : l'IA traite 100 % des tâches, seules celles où elle doute partent chez les humains."""
    created = []
    for text in (s.strip() for s in batch.texts):
        if not text:
            continue
        ai = await ai_router.classify(text)
        doubt = ai["confidence"] < config.CONFIDENCE_THRESHOLD
        t = new_task(context=text, question=REVIEW_QUESTION, options=ai_router.LABELS,
                     model_a=ai.get("model_a", ai["label"]), model_b=ai.get("model_b"),
                     note=ai.get("note") or f"{ai['model']} · confidence {round(ai['confidence'] * 100)}%",
                     stage=2 if doubt else int(ai.get("stage", 0)),
                     status="needs_human" if doubt else "ai_done",
                     final=None if doubt else {"answer": ai["label"], "by": "ai"})
        created.append(public_task(t))
    emit("tasks", stats=stats())
    return {"tasks": created, "stats": stats()}


def load_prepared() -> list[dict]:
    """Charge le lot préparé. Les réponses des modèles y sont écrites à l'avance ("scripted")."""
    created = []
    for d in json.loads(config.DEMO_TASKS_FILE.read_text(encoding="utf-8")):
        if d["id"] in TASKS or d.get("gold"):
            continue                       # les gold/pièges passent par gold_pool(), pas par la file
        options = d.get("options") or ([str(i) for i in range(d["scale"][0], d["scale"][1] + 1)] if d.get("scale") else None)
        if not options:
            continue                       # correction en texte libre : hors périmètre du MVP
        created.append(new_task(
            id=d["id"], type=d["type"], tier=d["tier"], context=d["context"], question=d["question"],
            options=options, model_a=d.get("model_a"), model_b=d.get("model_b"),
            ai_missing=d.get("ai_missing"), price_eur=d.get("price_eur", 0.01), source="scripted",
            stage=3 if d["tier"] == "expert" else 2, expected=d.get("expected"),
            pinned=d["id"] == config.DEMO_FIRST_TASK))
    return created


@app.post("/api/demo/seed")
async def seed():
    """Lot de démo : quelques avis passés dans le vrai routeur + le lot préparé."""
    await create_batch(Batch(texts=DEMO_REVIEWS))
    load_prepared()
    emit("tasks", stats=stats())
    return {"stats": stats()}


@app.get("/api/tasks")
async def list_tasks():
    return {"tasks": [public_task(t) for t in TASKS.values() if not t["gold"]], "stats": stats()}


# ---------------------------------------------------------------- gold questions et pièges
def gold_pool() -> list[dict]:
    """Gold questions (quality.py) + items gold/pièges du lot préparé (ex. trap-6c)."""
    pool = [{"context": g["text"], "question": REVIEW_QUESTION, "options": ai_router.LABELS,
             "answer": g["answer"], "trap": False, "tier": "crowd"} for g in quality.GOLD_QUESTIONS]
    try:
        for d in json.loads(config.DEMO_TASKS_FILE.read_text(encoding="utf-8")):
            if d.get("gold") and d.get("expected"):
                pool.append({"context": d["context"], "question": d["question"], "options": d["options"],
                             "answer": d["expected"], "trap": bool(d.get("trap")), "tier": d["tier"]})
    except FileNotFoundError:
        pass
    return pool


def llm_suspect(w: dict) -> bool:
    """Copieur d'IA présumé : score de preuves au-dessus du seuil du test séquentiel (security.py)."""
    return security.is_suspect(w)


def is_expert(w: dict) -> bool:
    """Expert par la preuve, pas par le diplôme : au moins 2 golds et 70 % de fiabilité."""
    return w["gold_total"] >= 2 and quality.reliability(w["gold_correct"], w["gold_total"]) >= 0.7


def weight(w: dict) -> float:
    """Poids du vote : fiabilité mesurée ; 0 si copie d'IA présumée (vote invisible)."""
    r = quality.reliability(w["gold_correct"], w["gold_total"])
    return 0.0 if llm_suspect(w) else r


# ---------------------------------------------------------------- travailleurs
class NewWorker(BaseModel):
    address: Optional[str] = None


def public_payout(p: dict) -> dict:
    return {k: v for k, v in p.items() if k != "leaves"}


def public_worker(w: dict) -> dict:
    hidden = ("served", "paying", "unpaid_receipts", "trap_results", "weak_flags", "withheld_receipts",
              "withheld_task_ids", "token", "pending_control")
    return {**{k: v for k, v in w.items() if k not in hidden},
            "reliability": quality.reliability(w["gold_correct"], w["gold_total"]),
            "expert": is_expert(w), "llm_suspect": llm_suspect(w),
            "evidence": security.evidence(w), "trust": security.state(w),
            "traps_seen": len(w["trap_results"]), "traps_failed": w["trap_results"].count(False),
            "blocked": quality.is_blocked(w["gold_correct"], w["gold_total"]),
            "payouts": [public_payout(p) for p in PAYOUTS.values() if p["worker_id"] == w["id"]]}


@app.post("/api/workers")
async def create_worker(body: NewWorker, request: Request):
    """Inscrit un travailleur. Sans adresse fournie, le SERVEUR lui crée un wallet testnet de démo :
    la clé privée lui est renvoyée une seule fois et n'est pas conservée par le serveur.
    Renvoie aussi un JETON secret, exigé ensuite pour recevoir et répondre aux tâches."""
    ip = request.client.host if request.client else "?"
    recent = SIGNUPS.setdefault(ip, deque())
    while recent and time.time() - recent[0] > 60:
        recent.popleft()
    if len(recent) >= config.NEW_WORKERS_PER_IP_PER_MIN:
        raise HTTPException(429, "Trop d'inscriptions depuis cette adresse, réessayez dans une minute")
    recent.append(time.time())
    private_key = None
    address = (body.address or "").strip()
    if address:
        if not address.startswith("kaspatest:"):
            raise HTTPException(400, "Adresse testnet attendue (kaspatest:...)")
    else:
        kp = new_keypair(config.NETWORK)
        address, private_key = kp["address"], kp["private_key"]
    w = {"id": "w" + secrets.token_hex(3), "address": address, "owed_sompi": 0, "paid_sompi": 0,
         "unpaid_task_ids": [], "unpaid_receipts": [], "receipts": [], "gold_total": 0, "gold_correct": 0,
         "trap_results": [], "answered": 0, "suspicious": 0,
         "signals": {"blur": 0, "paste": 0, "hidden": 0, "copy": 0},
         "served": 0, "paying": False, "token": secrets.token_urlsafe(16), "pending_control": None,
         **security.new_worker_fields()}
    WORKERS[w["id"]] = w
    if kaspa:
        try:
            await kaspa.watch(address)
        except Exception as e:
            del WORKERS[w["id"]]
            raise HTTPException(400, f"Adresse refusée par le nœud : {e}")
    emit("worker", stats=stats())
    return {"worker": public_worker(w), "private_key": private_key, "token": w["token"]}


def _worker(worker_id: str) -> dict:
    w = WORKERS.get(worker_id)
    if not w:
        raise HTTPException(404, "Travailleur inconnu")
    return w


def _authed(worker_id: str, token: Optional[str]) -> dict:
    """Seul le détenteur du jeton peut recevoir et répondre aux tâches de ce travailleur
    (sinon n'importe qui pourrait, avec un id lu sur /api/workers, faire rater des pièges à un juré)."""
    w = _worker(worker_id)
    if not token or not secrets.compare_digest(token, w["token"]):
        raise HTTPException(403, "Jeton du travailleur manquant ou invalide")
    return w


@app.get("/api/workers")
async def list_workers():
    return {"workers": [public_worker(w) for w in WORKERS.values()]}


@app.get("/api/workers/{worker_id}")
async def get_worker(worker_id: str):
    return {"worker": public_worker(_worker(worker_id))}


def _answered(t: dict, w: dict) -> bool:
    return any(a["worker_id"] == w["id"] for a in t["answers"])


@app.get("/api/workers/{worker_id}/next")
async def next_task(worker_id: str, x_worker_token: Optional[str] = Header(None)):
    """Sert la prochaine tâche.
    1. La tâche "épinglée" de la démo (le juré est l'expert) si elle n'a pas encore été faite.
    2. Une fois sur GOLD_EVERY, une gold question ou un piège, indiscernable des autres.
    3. Sinon la file d'attente ; les tâches d'expert sont réservées aux experts prouvés."""
    w = _authed(worker_id, x_worker_token)
    if quality.is_blocked(w["gold_correct"], w["gold_total"]):
        return {"task": None, "reason": "blocked"}
    # Un contrôle servi mais pas encore répondu est resservi : recharger la page ne permet pas
    # d'esquiver un piège ou une gold question.
    pending = TASKS.get(w["pending_control"] or "")
    if pending and pending["status"] == "needs_human" and not _answered(pending, w):
        return {"task": worker_view(pending)}
    pinned = TASKS.get(config.DEMO_FIRST_TASK)
    if pinned and pinned["pinned"] and not _answered(pinned, w) and not llm_suspect(w):
        return {"task": worker_view(pinned)}
    w["served"] += 1
    if security.wants_memory_trap(w):
        # Piège de mémoire : nouveaux comptes d'abord, à chaque tâche si "watch",
        # uniquement des contrôles si "suspect" (vote invisible).
        m = security.make_memory_trap()
        t = new_task(context="", question=security.MEMORY_QUESTION, options=m["options"], flash=m["flash"],
                     gold=True, trap=True, expected=m["word"], only_for=w["id"], source="memory")
        w["pending_control"] = t["id"]
        return {"task": worker_view(t)}
    if llm_suspect(w) or w["served"] % quality.GOLD_EVERY == 0:
        pool = [g for g in gold_pool() if g["tier"] == "crowd" or is_expert(w)]
        g = pool[w["gold_total"] % len(pool)]
        t = new_task(context=g["context"], question=g["question"], options=g["options"], tier=g["tier"],
                     gold=True, trap=g["trap"], expected=g["answer"], only_for=w["id"], source="gold")
        w["pending_control"] = t["id"]
        return {"task": worker_view(t)}
    for t in TASKS.values():
        if (t["status"] == "needs_human" and not t["gold"] and not _answered(t, w)
                and (t["tier"] != "expert" or is_expert(w))):
            return {"task": worker_view(t)}
    return {"task": None, "reason": "empty"}


class Answer(BaseModel):
    worker_id: str
    answer: str
    elapsed_ms: int = 0
    signals: dict = {}    # compteurs du navigateur : blur, paste, hidden, copy (complément, pas une preuve)


@app.post("/api/tasks/{task_id}/answer")
async def answer_task(task_id: str, body: Answer, x_worker_token: Optional[str] = Header(None)):
    w = _authed(body.worker_id, x_worker_token)
    t = TASKS.get(task_id)
    if not t or (t["status"] != "needs_human" and not t["pinned"]):
        raise HTTPException(404, "Tâche indisponible")
    is_decoy = body.answer == t.get("decoy")
    if body.answer not in t["options"] and not is_decoy:
        raise HTTPException(400, "Réponse invalide")
    if _answered(t, w) or (t["only_for"] or w["id"]) != w["id"]:
        raise HTTPException(409, "Déjà répondu")
    w["weak_flags"].append(security.weak_flag(body.signals))
    if w["pending_control"] == t["id"]:
        w["pending_control"] = None
    if is_decoy:
        # Leurre choisi : invisible et inatteignable pour un humain -> bot qui lit la page.
        # La réponse ne touche ni le consensus ni le solde.
        w["decoy_hits"] += 1
        w["answered"] += 1
        log.warning("leurre choisi par %s (score %s)", w["id"], security.evidence(w))
        emit("answer", worker_id=w["id"], stats=stats())
        return {"earned": False, "receipt": None, "worker": public_worker(w)}

    suspicious = quality.is_suspicious(body.elapsed_ms)
    w["answered"] += 1
    w["suspicious"] += suspicious
    for k in w["signals"]:
        w["signals"][k] += int(body.signals.get(k, 0) or 0)
    t["answers"].append({"worker_id": w["id"], "answer": body.answer, "elapsed_ms": body.elapsed_ms,
                         "weight": weight(w)})

    earned = True
    if t["gold"]:
        correct = body.answer == t["expected"]
        w["gold_total"] += 1
        w["gold_correct"] += correct
        if t["trap"]:
            w["trap_results"].append(correct)
        t["status"] = "resolved"
        earned = correct                      # une gold ratée n'est pas payée
    elif len(t["answers"]) >= config.HUMANS_PER_TASK:
        t["final"] = {**quality.consensus(t["answers"]), "by": "experts" if t["tier"] == "expert" else "crowd"}
        t["status"] = "resolved"
    if suspicious:
        earned = False                        # réponse trop rapide pour avoir lu

    receipt = None
    shadow = llm_suspect(w)                   # vote invisible : gains RETENUS (pas confisqués)
    if not shadow and w["withheld_sompi"]:    # repassé sous le seuil : on libère ce qui était retenu
        w["owed_sompi"] += w["withheld_sompi"]
        w["unpaid_task_ids"] += w["withheld_task_ids"]
        w["unpaid_receipts"] += w["withheld_receipts"]
        w["withheld_sompi"], w["withheld_task_ids"], w["withheld_receipts"] = 0, [], []
    if earned:
        dest = ("withheld_sompi", "withheld_task_ids", "withheld_receipts") if shadow else \
               ("owed_sompi", "unpaid_task_ids", "unpaid_receipts")
        w[dest[0]] += config.REWARD_SOMPI
        w[dest[1]].append(t["id"])
        body_r = {"v": 1, "task": t["id"], "worker": w["id"], "address": w["address"],
                  "amount_sompi": config.REWARD_SOMPI, "ts": int(time.time())}
        receipt = kaspa.sign_receipt(body_r) if kaspa else {
            "message": json.dumps(body_r, sort_keys=True, separators=(",", ":")), "signature": None}
        receipt["leaf"] = merkle.leaf(receipt["message"])
        w["receipts"].append(receipt)
        w[dest[2]].append(receipt["leaf"])

    emit("answer", worker_id=w["id"], stats=stats())
    if kaspa and w["owed_sompi"] >= config.PAYOUT_THRESHOLD_SOMPI and not w["paying"]:
        asyncio.create_task(do_payout(w))
    return {"earned": earned, "receipt": receipt, "worker": public_worker(w)}


async def do_payout(w: dict) -> None:
    """Paiement on-chain groupé : tout ce qui est dû à ce travailleur en UNE transaction.

    Payload = préfixe du protocole + travailleur + nombre de reçus + racine de Merkle des reçus.
    Le travailleur peut ensuite prouver que son reçu est dans ce paiement (GET .../proof).
    """
    w["paying"] = True
    amount, task_ids, leaves = w["owed_sompi"], list(w["unpaid_task_ids"]), list(w["unpaid_receipts"])
    w["owed_sompi"], w["unpaid_task_ids"], w["unpaid_receipts"] = 0, [], []
    root = merkle.root(leaves)
    payload = ("pohw:2:" + json.dumps({"w": w["id"], "n": len(leaves), "root": root}, separators=(",", ":"))).encode()
    try:
        res = await kaspa.payout(w["address"], amount, payload)
    except Exception as e:
        log.exception("paiement échoué")
        w["owed_sompi"] += amount                 # rien n'est perdu : on remet le solde dû
        w["unpaid_task_ids"] = task_ids + w["unpaid_task_ids"]
        w["unpaid_receipts"] = leaves + w["unpaid_receipts"]
        emit("payout_error", worker_id=w["id"], error=str(e))
        return
    finally:
        w["paying"] = False
    w["paid_sompi"] += amount
    p = {"txid": res["txid"], "worker_id": w["id"], "address": w["address"], "amount_sompi": amount,
         "task_ids": task_ids, "leaves": leaves, "merkle_root": root, "payload": payload.decode(),
         "fee_sompi": res["fee_sompi"], "mass": res["mass"], "status": "submitted",
         "submitted_at": res["submitted_at"], "pending_after_s": None, "mature_after_s": None,
         "explorer": config.EXPLORER_TX + res["txid"]}
    PAYOUTS[p["txid"]] = p
    emit("payout", payout=public_payout(p), stats=stats())
    for etype, at in EARLY_EVENTS.pop(p["txid"], []):
        _apply_chain_event(p, etype, at)


# ---------------------------------------------------------------- détection des copieurs d'IA
@app.get("/api/detector")
async def detector():
    """État du détecteur : score de chaque travailleur + taux MESURÉS sur les pièges de mémoire.
    Les taux mesurés servent à remplacer P_HUMAN_PASS / P_AI_FAIL dans security.py."""
    mem = [t for t in TASKS.values() if t["source"] == "memory" and t["answers"]]
    by_state: dict[str, list] = {}
    for t in mem:
        w = WORKERS.get(t["only_for"])
        if w:
            by_state.setdefault(security.state(w), []).append(t["answers"][0]["answer"] == t["expected"])
    return {
        "params": {"p_human_pass": security.P_HUMAN_PASS, "p_ai_fail": security.P_AI_FAIL,
                   "suspect_at": round(security.SUSPECT_AT, 2), "watch_at": security.WATCH_AT,
                   "trusted_at": round(security.TRUSTED_AT, 2), "llr_fail": round(security.LLR_FAIL, 2),
                   "llr_pass": round(security.LLR_PASS, 2)},
        "memory_traps": {st: {"answered": len(v), "passed": sum(v)} for st, v in by_state.items()},
        "workers": [{"id": w["id"], "trust": security.state(w), "evidence": security.evidence(w),
                     "traps": len(w["trap_results"]), "traps_failed": w["trap_results"].count(False),
                     "decoy_hits": w["decoy_hits"], "weak_signals": sum(w["weak_flags"]),
                     "withheld_sompi": w["withheld_sompi"]} for w in WORKERS.values()],
    }


# ---------------------------------------------------------------- infos, preuves, debug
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
        "demo_first_task": config.DEMO_FIRST_TASK,
        "explorer_tx": config.EXPLORER_TX,
        "kip9_storage_mass": storage_mass_table(config.NETWORK),
        "stats": stats(),
    }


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
    return {"payouts": [public_payout(p) for p in PAYOUTS.values()]}


@app.get("/api/payouts/{txid}/proof")
async def merkle_proof(txid: str, leaf: str):
    """Preuve qu'un reçu (son hash `leaf`) fait partie du paiement `txid`."""
    p = PAYOUTS.get(txid)
    if not p or leaf not in p["leaves"]:
        raise HTTPException(404, "Reçu absent de ce paiement")
    path = merkle.proof(p["leaves"], p["leaves"].index(leaf))
    return {"leaf": leaf, "path": path, "root": p["merkle_root"],
            "valid": merkle.verify(leaf, path, p["merkle_root"])}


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


# ---------------------------------------------------------------- QR code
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
