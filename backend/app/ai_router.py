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
Sans "stage", une tâche acceptée par l'IA est comptée à l'étage 0.

ÉTAT ACTUEL : un classifieur de SECOURS par lexique, volontairement simple et honnête
(il s'affiche "lexicon-baseline" dans l'interface). Il sert à faire tourner la démo sans
clé d'API. Evann : remplace le corps de `classify` par l'appel au vrai modèle (Gemini),
en gardant exactement le même format de retour. Idée pour la confiance : demander au
modèle une probabilité par classe, ou faire voter 2 modèles et prendre l'accord.
"""
import re

LABELS = ["positive", "negative", "neutral"]

_POS = {"great", "good", "love", "loved", "excellent", "perfect", "amazing", "fast", "best",
        "happy", "recommend", "works", "awesome", "super", "génial", "parfait", "top", "bien"}
_NEG = {"bad", "terrible", "awful", "broken", "broke", "slow", "worst", "refund", "hate",
        "disappointed", "useless", "late", "never", "poor", "nul", "mauvais", "cassé", "déçu"}
# Mots qui signalent une nuance ou de l'ironie : l'IA doit douter.
_HEDGE = {"but", "however", "although", "though", "yet", "mais", "pourtant", "sure", "thanks",
          "guess", "oh", "wow", "yeah", "kind", "sort", "except", "until", "if"}


async def classify(text: str) -> dict:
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
