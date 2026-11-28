"""Auto-test de la cascade IA SANS appel réseau : python -m backend.scripts.ai_selftest

Remplace l'appel Gemini par des réponses simulées pour vérifier les 4 chemins :
accord (étage 0), arbitre stable (étage 1), arbitre qui change d'avis (-> humains), API en panne.
Pour tester le VRAI modèle : mettre GEMINI_API_KEY dans .env puis
    python -m backend.scripts.ai_selftest --live "Oh great, another charger that lasts one week."
"""
import asyncio
import json
import sys

from backend.app import ai_router as ar


def fake(answers):
    """answers[model] = liste de dicts de probabilités renvoyés successivement."""
    calls = {m: list(v) for m, v in answers.items()}

    def _post(model, prompt):
        if calls.get("ERROR"):
            raise TimeoutError("simulated outage")
        probs = calls[model].pop(0)
        return "```json\n" + json.dumps(probs) + "\n```"
    return _post


async def main():
    if "--live" in sys.argv:
        text = sys.argv[-1]
        print("clé présente :", bool(ar.GEMINI_API_KEY))
        print(json.dumps(await ar.classify(text), indent=2, ensure_ascii=False))
        return
    ar.GEMINI_API_KEY = "test"
    ar.MODEL_A, ar.MODEL_B, ar.MODEL_ARBITER = "A", "B", "C"
    P, N, U = "positive", "negative", "neutral"
    cases = {
        "accord": {"A": [{P: .9, N: .05, U: .05}], "B": [{P: .8, N: .1, U: .1}]},
        "arbitre stable": {"A": [{P: .6, N: .3, U: .1}], "B": [{N: .7, P: .2, U: .1}],
                           "C": [{N: .9, P: .05, U: .05}, {N: .85, P: .1, U: .05}]},
        "arbitre qui change": {"A": [{P: .6, N: .3, U: .1}], "B": [{N: .7, P: .2, U: .1}],
                               "C": [{N: .6, P: .3, U: .1}, {P: .55, N: .35, U: .1}]},
        "API en panne": {"ERROR": [1]},
    }
    expect = {"accord": (0, P, True), "arbitre stable": (1, N, True),
              "arbitre qui change": (1, None, False), "API en panne": (None, None, None)}
    for name, answers in cases.items():
        ar._post = fake(answers)
        r = await ar.classify("Oh great, another charger that lasts exactly one week.")
        to_humans = r["confidence"] < 0.75
        print(f"{name:20s} -> stage={r.get('stage')} label={r['label']:8s} conf={r['confidence']:.2f} "
              f"humans={to_humans} | {r.get('note') or r['model']}")
        st, lab, accepted = expect[name]
        if st is not None:
            assert r["stage"] == st and accepted == (not to_humans), r
            if lab:
                assert r["label"] == lab, r
        else:
            assert r["model"] == "lexicon-baseline", r
    print("ALL AI ASSERTIONS PASSED")


asyncio.run(main())
