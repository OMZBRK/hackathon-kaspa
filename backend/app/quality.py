"""Contrôle qualité des réponses humaines (responsable : Evann).

Trois briques, toutes utilisées par le serveur :
- gold questions : tâches dont on connaît la réponse, glissées parmi les vraies ;
- score de fiabilité d'un travailleur, calculé sur ses gold questions ;
- consensus : vote des humains pondéré par leur fiabilité.
Plus un signal anti-bot simple (réponse trop rapide pour avoir lu).
"""
from collections import defaultdict

# Avis évidents : un humain attentif ne se trompe pas.
GOLD_QUESTIONS = [
    {"text": "Absolutely love it. Best purchase I made this year, works perfectly.", "answer": "positive"},
    {"text": "Arrived broken, support never answered, I want a refund. Terrible.", "answer": "negative"},
    {"text": "The package contains one charger and one cable.", "answer": "neutral"},
    {"text": "Awful quality, it stopped working after two days. Do not buy.", "answer": "negative"},
]

GOLD_EVERY = 3          # 1 tâche servie sur 3 est une gold question
MIN_HUMAN_MS = 700      # en dessous, personne n'a pu lire la tâche
MIN_RELIABILITY = 0.4   # en dessous (après 3 golds), le travailleur n'est plus payé


def reliability(gold_correct: int, gold_total: int) -> float:
    """Lissage de Laplace : un nouveau travailleur part à 0,5, puis le score suit ses golds."""
    return round((gold_correct + 1) / (gold_total + 2), 3)


def is_blocked(gold_correct: int, gold_total: int) -> bool:
    return gold_total >= 3 and reliability(gold_correct, gold_total) < MIN_RELIABILITY


def is_suspicious(elapsed_ms: int) -> bool:
    return elapsed_ms < MIN_HUMAN_MS


def consensus(answers: list[dict]) -> dict:
    """answers = [{"answer": str, "weight": fiabilité du travailleur}, ...]

    Renvoie la réponse gagnante et l'accord (part du poids total qu'elle représente).
    """
    scores: dict[str, float] = defaultdict(float)
    for a in answers:
        scores[a["answer"]] += a["weight"]
    total = sum(scores.values()) or 1.0
    winner = max(scores, key=scores.get)
    return {"answer": winner, "agreement": round(scores[winner] / total, 2), "votes": len(answers)}
