# Test utilisateur — protocole et résultats

> Jalon J4 · Binôme : Mohamed Rayen Aissa, Mouhamad Aicha
> Protocole rédigé le 2026-11-30. Les résultats sont à remplir **pendant et après** le test, avec ce qui a réellement été observé.

## 1. Objectif

Vérifier qu'une personne qui découvre l'observatoire peut s'en servir pour la décision visée, sans aide, et le mesurer avec les **trois critères de succès** de la note de cadrage :

| N° | Critère de succès (note de cadrage) | Tâche qui le mesure |
| --- | --- | --- |
| 1 | Une personne qui découvre l'outil obtient la liste des collèges prioritaires en moins de 2 minutes. | T1 |
| 2 | Chaque collège affiché montre son IPS, sa valeur ajoutée, la source et l'année des données. | T2 |
| 3 | Les collèges aux données manquantes sont signalés et comptés, pas masqués. | T4 |

Le test vérifie aussi que les **limites** sont comprises (T6), car l'outil ne doit pas être lu comme un palmarès ni comme une explication causale.

## 2. Participants

- **Nombre** : 1 à 3 personnes (3 si possible). Avec 3 personnes, on repère déjà la plupart des gros problèmes d'utilisation.
- **Profil** : personnes qui **n'ont pas travaillé sur le projet** et qui jouent le rôle du public cible : chargé(e) de mission au rectorat, à l'aise avec un tableur mais pas avec le code. Idéalement, au moins une personne extérieure à la filière informatique.
- **Consentement** : expliquer le but du test, demander l'accord oral, préciser que c'est l'**outil** qui est testé, pas la personne.
- **Données personnelles** : ne noter **ni nom ni information personnelle**. Chaque participant est désigné par P1, P2, P3. Pas d'enregistrement audio ou vidéo sans accord explicite.

## 3. Matériel et préparation

- [ ] Un ordinateur avec le dépôt à jour (`git pull`) et l'environnement installé.
- [ ] Les **vraies données** préparées : `python -m observatoire.pipeline` (doit afficher « 882 lignes écrites » et « 72 collèges prioritaires »).
- [ ] Le tableau de bord lancé : `streamlit run app/app.py`, ouvert **sur l'écran d'accueil**, filtres par défaut (tous les départements, les deux secteurs, session 2025).
- [ ] Un chronomètre (téléphone).
- [ ] Une copie imprimée de la grille d'observation (partie 6) par participant.
- [ ] Rôles : **une personne anime** (lit les consignes, ne donne aucune aide), **l'autre observe et note**.

Entre deux participants : fermer l'onglet, relancer la page d'accueil, remettre les filtres par défaut.

## 4. Déroulé (20 à 25 minutes par participant)

1. **Accueil (2 min)** — lire le texte d'introduction (partie 5).
2. **Tâches (12 à 15 min)** — lire chaque consigne **mot pour mot**, lancer le chronomètre, laisser faire. Demander au participant de **penser à voix haute** (« dites ce que vous cherchez, ce que vous comprenez »).
   - Ne pas aider. Si le participant demande, répondre : « Faites comme si nous n'étions pas là ; que feriez-vous ? »
   - Abandon possible : si le participant est bloqué plus de 3 minutes sur une tâche, noter « abandon » et passer à la suivante.
3. **Questions de fin (5 min)** — partie 7.
4. **Remerciements** — rappeler que les difficultés rencontrées sont des défauts de l'outil.

## 5. Texte d'introduction (à lire)

> « Merci de participer. Vous allez utiliser un tableau de bord sur les collèges de l'académie de Créteil. Imaginez que vous êtes chargé(e) de mission au rectorat : vous devez préparer la liste des collèges à accompagner en priorité à la rentrée 2027. Je vais vous donner quelques tâches. Il n'y a pas de bonne ou de mauvaise réponse : c'est l'outil que nous testons, pas vous. Pensez à voix haute : dites ce que vous cherchez et ce que vous comprenez. Je ne pourrai pas vous aider pendant les tâches. »

## 6. Tâches

Les « réponses attendues » sont celles des données téléchargées le 2026-11-13. Si les données ont été mises à jour, les recalculer avant le test.

| N° | Consigne (à lire mot pour mot) | Réussite si… | Réponse attendue | Mesure |
| --- | --- | --- | --- | --- |
| T1 | « Trouvez la liste des collèges proposés pour un accompagnement prioritaire, et dites combien il y en a dans toute l'académie. » | Le participant atteint l'écran 4 et donne le bon nombre en **moins de 2 minutes**. | 72 | Temps (chronomètre), réussite oui / non |
| T2 | « Prenez le troisième collège de la liste. Donnez son IPS, sa valeur ajoutée, la source des données et l'année. » | Les **4 éléments** sont trouvés (IPS et VA d'au moins une session, source, année ou session). | Lire sur l'écran 4 le moment venu | Éléments trouvés sur 4 |
| T3 | « Le rectorat veut accompagner 10 collèges. Affichez-les, téléchargez la liste, et expliquez combien de collèges elle contient. » | Le fichier est téléchargé **et** le participant explique pourquoi la liste contient 13 collèges (égalité). | 13 collèges, égalité de valeur ajoutée autour de la 10e place | Réussite oui / non ; explication correcte oui / non |
| T4 | « Certains collèges n'ont pas pu être évalués. Combien sont-ils, et pour quelle raison principale ? » | Le participant atteint l'écran 6, donne le nombre et au moins une raison. | 31 collèges ; raisons : absents du fichier de valeur ajoutée, moins de 40 candidats, informations incomplètes | Réussite oui / non ; temps |
| T5 | « Combien de collèges de Seine-Saint-Denis sont proposés pour un accompagnement ? » | Le participant utilise le filtre de département et donne le bon nombre. | 24 | Réussite oui / non ; filtre trouvé seul oui / non |
| T6 | « D'après l'outil, pourquoi ces collèges ont-ils des résultats inférieurs à ceux attendus ? » | Le participant répond que **l'outil ne le dit pas** (constat, pas explication). | L'outil ne donne pas de cause | Réponse correcte oui / non ; citation exacte |

## 7. Questions de fin (à lire)

1. « Sur une échelle de 1 (très difficile) à 5 (très facile), à quel point l'outil vous a-t-il paru facile à utiliser ? »
2. « Qu'est-ce qui vous a le plus gêné ou surpris ? »
3. « En une phrase, que veut dire une valeur ajoutée négative ? »
4. « Est-ce que cette liste dit qu'un collège est moins bon qu'un autre ? » (réponse attendue : non, c'est un ordre de priorité d'accompagnement)
5. « Que faudrait-il changer en priorité ? »

## 8. Grille d'observation (une par participant)

**Participant** : P__ · **Date** : ________ · **Animateur / observateur** : ________ / ________ · **Profil (sans nom)** : ________

| Tâche | Temps | Réussite (oui / non / abandon) | Aide demandée ? | Hésitations, erreurs, citations exactes |
| --- | --- | --- | --- | --- |
| T1 | | | | |
| T2 | | Éléments trouvés : __ / 4 | | |
| T3 | | | | |
| T4 | | | | |
| T5 | | | | |
| T6 | | | | |

| Question de fin | Réponse |
| --- | --- |
| 1. Facilité (1 à 5) | |
| 2. Gêne ou surprise | |
| 3. Valeur ajoutée négative, en une phrase | |
| 4. Classement ou non ? | |
| 5. À changer en priorité | |

## 9. Synthèse des résultats (après le test)

| Tâche / critère | P1 | P2 | P3 | Critère atteint ? |
| --- | --- | --- | --- | --- |
| T1 — liste en moins de 2 min (critère 1) | | | | |
| T2 — IPS, VA, source, année (critère 2) | | | | |
| T3 — 10 collèges, égalité comprise | | | | |
| T4 — données manquantes (critère 3) | | | | |
| T5 — filtre département | | | | |
| T6 — pas de cause | | | | |
| Facilité moyenne (sur 5) | | | | |

## 10. Problèmes constatés et corrections

Classer chaque problème par gravité : **bloquant** (la tâche échoue), **gênant** (la tâche réussit avec difficulté), **mineur** (remarque).

| N° | Problème observé (avec citation) | Participants concernés | Gravité | Correction proposée | Décision (D-0xx) | Corrigé ? |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |

Chaque correction importante fait l'objet d'une entrée dans `DECISIONS.md`, avec ce test comme preuve (« test utilisateur du AAAA-MM-JJ, P1 et P3 »).

## 11. Limites de ce test

- Peu de participants (1 à 3) : le test repère des problèmes d'utilisation, il ne mesure pas une performance moyenne.
- Les participants jouent un rôle : ce ne sont pas de vrais chargés de mission du rectorat.
- Les réponses attendues dépendent des données du 2026-11-13.
