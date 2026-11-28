# Proof of Human Work — comment ça marche, en clair

Document de référence pour le parcours utilisateur, les écrans et les réponses au jury.
Tout ce qui est écrit ici décrit le code de `main` (`v0.3.1`). Ce qui n'est pas fait est marqué comme tel.

## 1. Le principe en trois phrases

1. Une IA traite toutes les tâches et s'arrête dès qu'elle est sûre d'elle.
2. Quand elle doute, la tâche devient une question fermée posée à de vrais humains.
3. Chaque humain est payé en KAS, en quelques secondes, et le paiement prouve le travail.

> One-liner : *"AI does the work. When it doubts, a human answers, and gets paid on Kaspa in seconds."*

## 2. Les trois rôles

| Rôle | Ce qu'il fait | Son écran |
|---|---|---|
| **Le client** (un développeur IA) | Envoie un lot de tâches, récupère des réponses fiables | Tableau de bord (`index.html`) |
| **Le travailleur** (n'importe qui) | Scanne un QR code, répond à des questions courtes, est payé | Page mobile (`worker.html`) |
| **La plateforme** (nous) | Route les tâches, contrôle la qualité, paie | Serveur + trésorerie Kaspa |

## 3. Le parcours d'une tâche

```
Tâche ──► Étage 0 : deux modèles IA bon marché. D'accord ?        ── oui ──► réponse acceptée
              └─ non
          Étage 1 : un arbitre IA, interrogé deux fois dans les deux sens. Stable ? ── oui ──► acceptée
              └─ non
          Étage 2 : des humains votent. Le vote de chacun pèse selon sa fiabilité ──► réponse acceptée
          Étage 3 : questions de niche, réservées aux experts prouvés ──► réponse acceptée
```

La tâche s'arrête à l'étage le moins cher qui donne une réponse fiable. L'humain n'est pas « meilleur que
l'IA » : il est **l'arbitre indépendant** quand les IA ne sont pas d'accord entre elles.

## 4. Comment quelqu'un reçoit de l'argent

C'est le point central. Il se passe quatre choses, dans cet ordre.

| # | Ce qui se passe | Délai | Où ça vit |
|---|---|---|---|
| 1 | **Il répond** à une question | — | page mobile |
| 2 | **Il reçoit un reçu signé** par la plateforme : « telle tâche, tel travailleur, tel montant » | immédiat | hors chaîne |
| 3 | **Le paiement part** sur Kaspa dès que son solde dû atteint le seuil | < 1 s pour être vu (*Pending*) | on-chain |
| 4 | **L'argent devient dépensable** (*Mature*) | ~12 s | on-chain |

Trois choses à comprendre :

- **Pourquoi un reçu d'abord, et pas un paiement par tâche ?** Kaspa refuse les trop petites sorties (règle
  KIP-9) : en dessous d'environ 0,2 KAS, une transaction n'est plus standard. On ne peut donc pas envoyer un
  centime par tâche. Le reçu est la promesse signée ; le paiement regroupe plusieurs reçus.
- **Comment prouver qu'on a été payé pour une tâche précise ?** La transaction contient une empreinte
  (la racine de Merkle) de tous les reçus qu'elle règle. Avec son reçu et un court chemin de hashes, un
  travailleur prouve que sa tâche est dans le paiement, sans révéler celles des autres.
- **A-t-il besoin d'un wallet ?** Non. S'il n'a pas d'adresse Kaspa, la plateforme lui en crée une et lui
  donne la clé une seule fois. Dans la démo, c'est notre serveur qui la génère (il ne la conserve pas).

Pour la démo, le seuil est réglé à 1 tâche = 1 paiement de 1 KAS de testnet, pour que le juré voie le
paiement tout de suite. En usage réel, le seuil regroupe plusieurs tâches.

## 5. Quand n'est-on PAS payé ?

| Cas | Ce qui arrive |
|---|---|
| Question de contrôle ratée (gold question ou piège) | Pas de gain pour cette réponse, la fiabilité baisse |
| Réponse en moins de 0,7 s | Pas de gain : personne n'a pu lire |
| Compte marqué « suspect » (copie d'IA présumée) | Gains **retenus**, pas confisqués ; libérés s'il redevient fiable |
| Fiabilité sous 40 % après 3 contrôles | Plus aucune tâche servie |
| Paiement en échec (réseau, trésorerie vide) | Rien n'est perdu : le montant reste dû et repart à la réponse suivante |

## 6. Que se passe-t-il s'il y a des bots ?

Le risque est précis : quelqu'un qui recopie les réponses d'une IA au lieu de répondre lui-même. On ne peut
pas l'empêcher, alors on le **détecte par ses réponses**, pas par son comportement.

| Mécanisme | Idée | Ce que ça attrape |
|---|---|---|
| **Piège de mémoire** | Un mot s'affiche 2,5 s en texte animé avant la question. Une capture d'écran n'en montre que du bruit. | Celui qui envoie des captures à une IA |
| **Bouton leurre** | Une réponse invisible pour un humain, lisible par un programme | Le script qui lit la page |
| **Gold questions** | Des questions dont on connaît la réponse, glissées parmi les vraies | Celui qui répond au hasard |
| **Score cumulé** | Chaque piège raté fait monter le score, chaque piège réussi le fait baisser | Évite de punir une seule erreur |

Ce que devient un compte selon son score :

| État | Conséquence |
|---|---|
| `trusted` | Moins de pièges |
| neutre | 1 tâche sur 4 est un piège |
| `watch` | Un piège à chaque tâche |
| `suspect` | Son vote ne compte plus, ses gains sont retenus, il ne reçoit plus que des pièges |

Le suspect ne voit aucun message d'erreur : il continue de répondre, mais n'influence plus les résultats.

**Limites honnêtes.** Un bot écrit spécialement contre nous peut décoder le mot animé. Les taux utilisés
par le score (un humain réussit 95 % des pièges, une IA en rate 75 %) sont des **hypothèses** tant que
l'expérience avec de vrais bots n'est pas faite. Les signaux du navigateur (copier, changer d'onglet)
peuvent être falsifiés, donc ils ne suffisent jamais à signaler quelqu'un.

## 7. Que se passe-t-il si plusieurs personnes répondent en même temps ?

| Situation | Comment c'est géré |
|---|---|
| Plusieurs travailleurs sur la même tâche | Chacun ne peut répondre qu'une fois ; leurs votes sont agrégés, pondérés par la fiabilité |
| Plusieurs paiements à envoyer au même moment | Ils passent **un par un** (file d'attente). La monnaie rendue à la trésorerie est réutilisable tout de suite, donc ils s'enchaînent sans attente |
| Un travailleur déclenche deux paiements en parallèle | Impossible : un seul paiement en cours par travailleur |
| Quelqu'un répond à la place d'un autre | Impossible sans son **jeton secret**, donné à l'inscription |
| Un script crée des comptes en boucle pour vider la trésorerie | Inscriptions limitées par adresse IP et par minute |
| Le serveur redémarre | **Tout l'état est perdu** (tâches, soldes dus) : il est en mémoire. Les paiements déjà faits, eux, sont sur la chaîne |

**Mesuré :** trois travailleurs payés à la suite, chacun vu en moins d'une seconde.
**Non mesuré :** la charge au-delà (des dizaines de personnes en même temps). Un seul serveur et une seule
trésorerie, c'est suffisant pour une démo, pas pour de la production.

## 8. Ce que le tableau de bord (« panel ») doit faire comprendre

Dans cet ordre, sans jargon :

1. **Ce que l'IA a réglé seule**, et ce qu'elle a envoyé aux humains (les 4 étages).
2. **Qui est connecté**, et pour chacun : fiable, sous surveillance ou suspect.
3. **L'argent** : dû (reçus signés), payé (on-chain), frais, coût par réponse vérifiée.
4. **Les paiements en direct** : envoyé → vu → dépensable, avec le lien vers l'explorateur.

Tout le reste (tableau KIP-9, payload brut, adresse de trésorerie) est du détail technique : utile pour le
jury Kaspa, à ranger dans une section repliable.

## 9. Chiffres mesurés sur testnet-10

| Mesure | Valeur |
|---|---|
| Paiement vu par le travailleur | 0,7 à 0,9 s |
| Paiement dépensable | 10,5 à 13 s |
| Frais pour 1 KAS payé | 0,0022 KAS (0,22 %) |
| Plus petite sortie standard testée | 0,2 KAS |
