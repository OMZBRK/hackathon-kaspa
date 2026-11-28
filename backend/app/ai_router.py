"""Routeur IA -> humain (responsable : Evann).

CONTRAT (le reste du code ne dépend que de ça) :

    await classify(text) -> {"label": "positive"|"negative"|"neutral",
                             "confidence": float entre 0 et 1,
                             "model": str}

Le serveur envoie la tâche aux humains quand confidence < CONFIDENCE_THRESHOLD.

Clés OPTIONNELLES pour la cascade (le serveur les affiche si elles sont présentes) :
    "stage":   0 si les 2 modèles bon marché sont d'accord, 1 si l'arbitre a tranché
    "model_a": réponse du 1er modèle        "model_b": réponse du 2e modèle
    "note":    texte court, ex. "arbiter flipped under swap test"

CASCADE IMPLÉMENTÉE (étages 0 et 1) avec Gemini, si GEMINI_API_KEY est dans .env :
  étage 0 : 2 modèles (A et B) classent l'avis EN PARALLÈLE, chacun donne une probabilité
            par classe. D'accord -> confiance = la plus faible des deux. Désaccord -> étage 1.
  étage 1 : un ARBITRE, appel neuf et SANS CONTEXTE, appelé 2 FOIS avec l'ordre des
            étiquettes inversé (test d'inversion). Stable et confiant -> accepté à l'étage 1.
            Il change d'avis ou doute -> confiance 0 -> les humains.
On ne fait jamais confiance à un modèle qui se juge lui-même : le signal, c'est le
DÉSACCORD entre modèles et l'INSTABILITÉ de l'arbitre.

Sans clé, ou si l'API échoue : repli HONNÊTE sur le classifieur par lexique, affiché
"lexicon-baseline" dans l'interface (la démo continue de tourner).
"""
import asyncio
import json
import logging
import os
import re
import urllib.error
import urllib.request

from . import config  # noqa: F401  (charge .env AVANT de lire GEMINI_API_KEY)

log = logging.getLogger("pohw.ai")

LABELS = ["positive", "negative", "neutral"]

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
# Modèles actuels (nov. 2026). Les gemini-2.5 répondent 404 aux NOUVELLES clés (« no longer available
# to new users ») : ne pas les utiliser avec une clé créée aujourd'hui.
MODEL_A = os.getenv("GEMINI_MODEL_A", "gemini-3.1-flash-lite").strip()
MODEL_B = os.getenv("GEMINI_MODEL_B", "gemini-3.5-flash-lite").strip()
MODEL_ARBITER = os.getenv("GEMINI_MODEL_ARBITER", "gemini-3.8-flash").strip()
ARBITER_MIN_CONF = float(os.getenv("ARBITER_MIN_CONF", "0.8"))
TIMEOUT_S = float(os.getenv("GEMINI_TIMEOUT_S", "10"))
_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

_PROMPT = """You classify one customer review. Possible labels, in this order: {labels}.
Return ONLY a JSON object giving a probability for each label (they must sum to 1), e.g.
{{"{l0}": 0.7, "{l1}": 0.2, "{l2}": 0.1}}
Use low, spread-out probabilities when the review is ambiguous, ironic or sarcastic.

Review: \"\"\"{text}\"\"\""""


# ---------------------------------------------------------------- appel Gemini (sans dépendance)
def _post(model: str, prompt: str) -> str:
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                       "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}).encode()
    req = urllib.request.Request(_URL.format(model=model), data=body, method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": GEMINI_API_KEY})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:      # message de Google lisible dans les logs (404 modèle, 429 quota...)
        raise RuntimeError(f"Gemini {model}: HTTP {e.code} {e.read()[:200]!r}") from None
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _parse(raw: str) -> dict:
    """Probabilités {label: p} normalisées. Tolère les ```json ...``` autour du JSON."""
    m = re.search(r"\{.*\}", raw, re.S)
    probs = json.loads(m.group(0) if m else raw)
    probs = {k.lower().strip(): float(v) for k, v in probs.items() if k.lower().strip() in LABELS}
    total = sum(probs.values())
    if not probs or total <= 0:
        raise ValueError(f"réponse illisible : {raw[:80]}")
    return {k: probs.get(k, 0.0) / total for k in LABELS}


async def _ask(model: str, text: str, order: list[str]) -> dict:
    prompt = _PROMPT.format(labels=", ".join(order), l0=order[0], l1=order[1], l2=order[2], text=text)
    probs = _parse(await asyncio.to_thread(_post, model, prompt))
    label = max(probs, key=probs.get)
    return {"label": label, "p": round(probs[label], 2), "probs": probs}


# ---------------------------------------------------------------- cascade
async def classify(text: str) -> dict:
    if not GEMINI_API_KEY:
        return _lexicon(text)
    try:
        a, b = await asyncio.gather(_ask(MODEL_A, text, LABELS), _ask(MODEL_B, text, LABELS))
    except Exception as e:                     # réseau, quota, JSON invalide... la démo continue
        log.warning("Gemini indisponible (%s) : repli sur le lexique", e)
        out = _lexicon(text)
        out["note"] = f"lexicon-baseline (AI API unavailable: {type(e).__name__})"
        return out

    common = {"model_a": f"{a['label']} ({a['p']:.0%})", "model_b": f"{b['label']} ({b['p']:.0%})"}
    if a["label"] == b["label"]:
        conf = min(a["p"], b["p"])
        return {"label": a["label"], "confidence": round(conf, 2), "stage": 0,
                "model": f"{MODEL_A} + {MODEL_B}", **common,
                "note": f"tier 0: both cheap models agree · confidence {conf:.0%}"}

    # Étage 1 : arbitre sans contexte, test d'inversion (ordre des étiquettes inversé).
    try:
        r1, r2 = await asyncio.gather(_ask(MODEL_ARBITER, text, LABELS),
                                      _ask(MODEL_ARBITER, text, LABELS[::-1]))
    except Exception as e:
        log.warning("arbitre indisponible (%s) : on envoie aux humains", e)
        return {"label": a["label"], "confidence": 0.0, "stage": 0, "model": f"{MODEL_A} + {MODEL_B}",
                **common, "note": "models disagree, arbiter unavailable -> humans"}

    stable = r1["label"] == r2["label"]
    conf = min(r1["p"], r2["p"]) if stable else 0.0
    sides_with_one = r1["label"] in (a["label"], b["label"])
    if stable and sides_with_one and conf >= ARBITER_MIN_CONF:
        return {"label": r1["label"], "confidence": round(conf, 2), "stage": 1,
                "model": f"arbiter {MODEL_ARBITER}", **common,
                "note": f"tier 1: models disagree, arbiter stable under swap test ({conf:.0%})"}
    why = "arbiter flipped under swap test" if not stable else f"arbiter unsure ({conf:.0%})"
    return {"label": r1["label"], "confidence": 0.0, "stage": 1, "model": f"arbiter {MODEL_ARBITER}",
            **common, "note": f"models disagree, {why} -> humans"}


# ---------------------------------------------------------------- repli : lexique
_POS = {"great", "good", "love", "loved", "excellent", "perfect", "amazing", "fast", "best",
        "happy", "recommend", "works", "awesome", "super", "génial", "parfait", "top", "bien"}
_NEG = {"bad", "terrible", "awful", "broken", "broke", "slow", "worst", "refund", "hate",
        "disappointed", "useless", "late", "never", "poor", "nul", "mauvais", "cassé", "déçu"}
# Mots qui signalent une nuance ou de l'ironie : l'IA doit douter.
_HEDGE = {"but", "however", "although", "though", "yet", "mais", "pourtant", "sure", "thanks",
          "guess", "oh", "wow", "yeah", "kind", "sort", "except", "until", "if"}


def _lexicon(text: str) -> dict:
    words = re.findall(r"[a-zàâçéèêëîïôûùüÿœ']+", text.lower())
    pos = sum(w in _POS for w in words)
    neg = sum(w in _NEG for w in words)
    hedge = sum(w in _HEDGE for w in words)

    if pos == 0 and neg == 0:
        label, conf = "neutral", 0.55
    elif pos and neg:
        label, conf = ("positive" if pos > neg else "negative"), 0.50 + 0.08 * abs(pos - neg)
    else:
        label, conf = ("positive" if pos else "negative"), min(0.97, 0.80 + 0.06 * (pos + neg))
    conf = max(0.34, conf - 0.2 * min(hedge, 2))  # 0.34 ~ hasard sur 3 classes
    return {"label": label, "confidence": round(conf, 2), "model": "lexicon-baseline"}
