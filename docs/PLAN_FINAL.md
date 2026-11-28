# Plan final — Proof of Human Work (point à 15h00)

Soumission Devpost **avant 15h55**. Gel des fonctionnalités à **15h00**. Pitch à 16h10 (3 min + 2 min de questions, en anglais).

Repo : https://github.com/OMZBRK/hackathon-kaspa — version publiée : **`v0.3.1` sur `main`** (identique à `dev`).

---

## 1. Où on en est

Tout le monde repart de `dev` :

```bash
git checkout dev
git pull origin dev
```

Les branches `front` et `security-ai` ont été fusionnées dans `dev` puis dans `main`, et testées ensemble avec de vrais paiements.

| Ça marche pour de vrai (testé) | Ça ne marche pas encore |
|---|---|
| QR code public, joignable en 4G | Expérience anti-LLM (bots + graphique) : scripts présents, pas lancés |
| Tâche expert 6b servie en premier au juré | Slides : à finir · vidéo de secours : c'est une reconstitution, à présenter comme telle |
| Reçu signé immédiat | Test QR sur un vrai iPhone en 4G : pas encore confirmé |
| Paiement KAS réel sur testnet-10 | Gemini renvoie parfois une erreur 503 (surcharge) : la tâche part alors chez les humains |
| Pending en < 1 s, Mature en ~12 s, affichés en direct | |
| Racine de Merkle des reçus dans le payload | |
| Gold questions, fiabilité, consensus pondéré | |
| Jeton par travailleur, bouton leurre, pièges de mémoire, score séquentiel | |
| **Vraie cascade Gemini** (2 modèles + arbitre), clé en place sur le PC de démo depuis 14h52 | |
| Autotests IA et sécurité : passent tous les deux | |

**Adresse de la démo :** `http://91.134.136.120:8080/worker.html` (tunnel vers le PC d'Omar).
**Un seul serveur paie : celui d'Omar.** Ne lancez pas de paiements depuis vos PC.

---

## 2. Qui fait quoi maintenant

### Evann — IA et qualité

| # | À faire | Pour quand |
|---|---|---|
| 1 | **Envoyer la clé Gemini à Omar en message privé** (jamais dans git). Sans elle, les étages 0 et 1 sont simulés devant le jury. | **Tout de suite** |
| 2 | Confirmer que les 3 commits de `security-ai` (signés « Claude ») sont bien les tiens | Tout de suite |
| 3 | Lancer l'expérience anti-LLM : humains, bot copieur (`backend/scripts/llm_bot.py`), bot qui clique. Produire le nuage de points et la matrice de confusion | 14h45 |
| 4 | Tester le piège 6c sur les vrais modèles : répondent-ils 10 au lieu de 100 ? Noter le résultat | 14h45 |
| 5 | Donner à Clément le graphique et les 2 ou 3 chiffres de la slide « détecteur » | 15h00 |
| 6 | Corriger `security_selftest.py` (paquet de test absent de `requirements.txt`) ou le retirer | si le temps le permet |

Une fois la clé reçue, Omar redémarre le serveur et on vérifie ensemble que l'étage 1 n'affiche plus 0 %.

### Clément — front, démo, slides

| # | À faire | Pour quand |
|---|---|---|
| 1 | **Tester la démo sur un vrai téléphone en 4G** (wifi coupé) : scanner le QR code, répondre, voir Pending puis Mature | **Tout de suite** |
| 2 | Recharger tout onglet resté ouvert sur l'ancienne page : la nouvelle exige un jeton | Tout de suite |
| 3 | **Slides** (plan dans le MEGA PROMPT, section 10) | 15h30 |
| 4 | Préparer un téléphone de secours, page déjà ouverte, à tendre au juré | 15h30 |
| 5 | **Enregistrer la vidéo de démo de secours** | 15h30 |
| 6 | Retouches visuelles éventuelles sur `worker.html` et `index.html` | avant 15h00 seulement |

### Omar — Kaspa et backend

| # | À faire | Pour quand |
|---|---|---|
| 1 | Garder ouverts le terminal du tunnel et l'application qui fait tourner le serveur | jusqu'à la fin du pitch |
| 2 | Ajouter la clé Gemini au `.env` dès réception, redémarrer, vérifier l'étage 1 | dès réception |
| 3 | Recharger le tableau de bord et charger le lot de démo juste avant le pitch | 16h05 |
| 4 | Préparer ses réponses au jury (section 5) | 15h30 |
| 5 | **Soumettre sur Devpost** : lien du repo + slides | **avant 15h55** |
| 6 | Après le pitch : effacer le relais et la règle de pare-feu sur le VPS (`docs/HANDOFF.md`, section 9) | après le pitch |

---

## 3. Ce dont chacun a besoin des autres

| Qui attend | Quoi | De qui |
|---|---|---|
| Omar | La clé Gemini, en privé | Evann |
| Clément | Le graphique et les chiffres du détecteur | Evann |
| Clément | Les mesures Kaspa et le lien de transaction (section 4) | déjà ci-dessous |
| Tous | Le résultat du test téléphone en 4G | Clément |
| Tous | Les slides, pour la soumission | Clément |

---

## 4. Chiffres mesurés, à utiliser tels quels

| Mesure | Valeur |
|---|---|
| Paiement vu par le travailleur (Pending) | 0,7 à 0,9 s |
| Paiement dépensable (Mature) | 10,5 à 13 s |
| Frais pour 1 KAS payé | 0,0022 KAS (0,22 %) |
| Sortie de 0,1 KAS | masse 100 000 = limite standard (KIP-9) |
| Sortie de 1 KAS | masse ~10 000 |
| 10 sorties de 1 KAS dans une transaction | 100 011, au-dessus de la limite |

Transaction à montrer : https://tn10.kaspa.stream/transactions/fb5f11f16b1e6d8e57d5bb07afefedab850acde7e3becfcfa97c3dadb6042636

**À corriger dans le pitch et les slides :**
- dire **« about 0.002 KAS per payout on testnet »**, pas 0,0001 ;
- dire **« spendable in about twelve seconds »**, pas dix ;
- dire **« demo wallet generated by our server, key never stored »**, pas « wallet créé dans le navigateur » ;
- dire **« built natively for Kaspa »**, pas « impossible ailleurs ».

---

## 5. Réel ou simulé : la liste à connaître par cœur

Le jury peut demander « qu'est-ce qui est réel ? ». Réponse exacte, à tenir à jour :

| Élément | Réel ? |
|---|---|
| Paiements, reçus signés, racine de Merkle, suivi Pending → Mature | Oui, sur testnet-10 |
| Réponses humaines, consensus, golds, score de fiabilité | Oui |
| Chiffres KIP-9 | Oui, calculés par le SDK |
| Détection du bouton leurre et comptage des pièges | Oui |
| Étages 0 et 1 de la cascade | Oui : 2 modèles Gemini + arbitre avec test d'inversion. Si Gemini est indisponible (503), repli affiché « lexicon-baseline » et envoi aux humains |
| Détecteur : pièges de mémoire, leurre, score séquentiel, vote invisible | Oui, testé par autotest |
| Taux du détecteur (95 % / 75 %) | **Hypothèses**, tant que l'expérience des bots n'est pas faite |
| Les 3 modèles sont de la même famille (Gemini) | Vrai, donc angles morts partagés ; configurable dans `.env` |
| Vidéo de secours | **Reconstitution** à partir d'un paiement mesuré, pas un enregistrement |
| Réponses des modèles sur le lot préparé | **Non**, écrites à l'avance (étiquetées « scripted models ») |
| Wallet du juré | Créé par notre serveur, pas dans son navigateur |
| Escalade automatique foule → experts, prix dynamique, échéances | **Non**, pas faits |
| Mainnet | **Non**, testnet uniquement |

---

## 6. Planning

| Heure | Étape |
|---|---|
| Maintenant | Clé Gemini à Omar · test téléphone 4G |
| 14h45 | Expérience anti-LLM terminée, graphique prêt |
| **15h00** | **Gel : plus aucune fonctionnalité.** Corrections de bugs uniquement |
| 15h00–15h30 | Slides · vidéo de secours · téléphone de secours |
| 15h30–15h50 | Deux répétitions chronométrées · questions du jury |
| **Avant 15h55** | **Soumission Devpost** |
| 16h05 | Tableau de bord rechargé, lot de démo chargé, tunnel vérifié |

## 7. Si quelque chose casse pendant la démo

| Problème | Quoi faire |
|---|---|
| La page ne s'ouvre pas sur le téléphone du juré | Tendre le téléphone de secours |
| Le tunnel est tombé | Omar relance la commande SSH (section 9 du `HANDOFF.md`) |
| Le paiement ne part pas | Montrer la transaction déjà faite dans l'explorateur, et le dire |
| Tout est en panne | Lancer la vidéo de secours |

Règle commune : **ne jamais présenter comme réel ce qui est simulé.**
