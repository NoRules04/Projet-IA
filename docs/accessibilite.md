# Accessibilité — grille de vérification

> Jalon J4 · Binôme : Mohamed Rayen Aissa, Mouhamad Aicha
> Grille préparée le 2026-11-30. Référence : les règles WCAG 2.1 (Web Content Accessibility Guidelines), niveau AA, utilisées en France par le RGAA.
> Statuts : **conforme** (vérifié, avec la preuve), **non conforme** (problème constaté), **à vérifier** (demande un test dans le navigateur, à faire par le binôme).

## 1. Ce qui a déjà été vérifié (par calcul ou par test automatique)

| Règle (WCAG) | Ce qu'on vérifie | Statut | Preuve |
| --- | --- | --- | --- |
| 1.4.1 Utilisation de la couleur | L'information n'est jamais portée par la couleur seule | conforme | Écran 2 : collèges proposés = triangles pleins, autres = cercles vides, légende écrite ; écran 3 : symboles ▲ / ○ et titres ; tableau sous chaque graphique (D-011, D-012) |
| 1.4.3 Contraste du texte (min. 4,5:1) | Couleur d'accent de l'interface | conforme | Bleu #1F4E79 sur blanc : 8,7:1 (calcul selon la formule WCAG) |
| 1.4.3 Contraste du texte | Gris foncé des lignes de repère | conforme | #595959 sur blanc : 7,0:1 |
| 1.4.3 Contraste du texte | Texte normal de Streamlit | conforme | Couleur mesurée dans Chrome le 2026-11-30 : #2F2D2B sur fond blanc #FFFFFF, 13,7:1 |
| 1.4.3 Contraste du texte | Texte des annotations des graphiques | conforme | #262626 sur blanc : 15,1:1 |
| 1.4.11 Contraste des éléments graphiques (min. 3:1) | Marques des graphiques | conforme | Bleu #2a78d6 : 4,4:1 ; gris #8c8c8c : 3,4:1 ; palette passée au validateur de couleurs (séparation pour les daltoniens : ΔE 15,3) |
| 1.1.1 Contenu non textuel | Chaque graphique a une alternative en texte | conforme | Écran 2 : phrase de lecture + tableau des données ; écran 5 : tableau de chiffres + phrase de lecture avant chaque graphique |
| 2.4.2 Titre de page | Le titre de l'onglet décrit le site | conforme | « Observatoire — collèges de l'académie de Créteil » (`st.set_page_config`) ; le fichier envoyé par Streamlit porte d'abord le titre « Streamlit », remplacé au chargement |
| 2.4.6 En-têtes et étiquettes | Chaque écran a un titre qui dit ce qu'il montre | conforme | Titres testés dans `tests/test_app.py` (ex. « Vue d'ensemble : milieu social et résultats au brevet, session 2025 ») |
| 3.3.1 Identification des erreurs | Messages clairs en cas de problème | conforme | Fichier absent, illisible, incomplet ou vide ; aucun département ou secteur sélectionné ; sélection vide : messages testés dans `tests/test_app.py` |
| 3.1.2 Langue (vocabulaire) | Vocabulaire du public, sans jargon non expliqué | conforme | Mots expliqués sur l'accueil (« Les mots à connaître ») ; corrélations écrites en mots (D-013) ; test de vocabulaire (pas de « classement », « palmarès », « mauvais collège ») |

## 2. Problèmes constatés et corrections

| Règle (WCAG) | Problème | Statut | Correction et vérification |
| --- | --- | --- | --- |
| 3.1.1 Langue de la page | Streamlit envoie toutes les pages avec `<html lang="en">` (fichier `streamlit/static/index.html`), sans option pour le changer. Un lecteur d'écran pouvait lire le français avec une prononciation anglaise. | **corrigé** (D-018) | Un script inséré sur chaque écran (`commun.appliquer_accessibilite`, appelé par `app/app.py` avant le menu) passe la langue en `fr` au chargement. **Vérifié le 2026-11-30 dans Chrome**, après exécution des scripts : `lang="fr"` sur les 7 écrans. Test : `test_langue_francaise_et_couleur_des_legendes`. Limite : le fichier envoyé contient toujours `lang="en"` ; la langue change une fraction de seconde après le chargement. |
| 1.4.3 Contraste du texte | Les petites légendes (`st.caption`), qui portent les **lignes de source**, risquaient d'être trop pâles. | **conforme**, couleur imposée (D-018) | Mesure dans Chrome le 2026-11-30 : Streamlit 1.67 les affichait en #2F2D2B (13,7:1), déjà conforme ; l'estimation de 3,7:1 faite d'après le code de Streamlit était **fausse**. Pour ne plus dépendre du choix de Streamlit (qui peut changer avec une nouvelle version), la couleur #595959 (7,0:1, D-011) est imposée à toutes les légendes. Vérifié dans Chrome : `rgb(89, 89, 89)` sur les 7 écrans. |

## 3. À vérifier dans le navigateur (par le binôme)

Faire ces vérifications avec les vraies données, sur Chrome ou Edge, puis remplir les colonnes « Statut » et « Constat ».

| Règle (WCAG) | Comment vérifier | Statut | Constat (date, écran, ce qui a été vu) |
| --- | --- | --- | --- |
| 2.1.1 Clavier | Débrancher la souris. Avec **Tab**, **Maj+Tab**, **Entrée**, **Espace** et les flèches : changer d'écran dans le menu, modifier chaque filtre, choisir une règle, choisir « 10 premiers », télécharger le CSV, trier un tableau. | à vérifier | |
| 2.4.7 Focus visible | Pendant le test au clavier : voit-on toujours où l'on se trouve (contour autour de l'élément) ? | à vérifier | |
| 2.4.3 Ordre du focus | L'ordre de passage avec Tab suit-il l'ordre de lecture (barre latérale, puis page de haut en bas) ? | à vérifier | |
| 1.4.4 Agrandissement du texte | **Ctrl +** jusqu'à 200 % : tout le texte reste lisible, rien n'est coupé, les tableaux défilent. | à vérifier | |
| 1.4.10 Affichage sur écran étroit | Outils de développement (F12) → mode appareil, largeur **320 px** : pas de défilement horizontal de la page entière (sauf tableaux et graphiques). | à vérifier | |
| 1.4.3 Légendes | Clic droit sur une ligne « Source : … » → Inspecter → onglet « Styles » : relever la couleur réelle et son contraste (Chrome l'affiche dans le sélecteur de couleur). | conforme | Mesuré le 2026-11-30 (Chrome sans fenêtre, 7 écrans) : #595959, 7,0:1. À recontrôler à la main si vous le souhaitez. |
| 1.3.1 Structure | F12 → onglet « Éléments » : les titres de chaque écran sont-ils de vrais titres (`h1`, `h2`, `h3`) dans le bon ordre ? | à vérifier | |
| 4.1.2 Nom des commandes | Avec un lecteur d'écran (NVDA, gratuit, sous Windows) ou l'arbre d'accessibilité de Chrome (F12 → Éléments → Accessibilité) : chaque filtre et chaque bouton a-t-il un nom compréhensible ? | à vérifier | |
| Audit automatique | F12 → **Lighthouse** → catégorie « Accessibilité » → analyser l'accueil et l'écran 4. Noter le score et chaque problème signalé. | à vérifier | Score accueil : ___ / 100 · Score écran 4 : ___ / 100 |
| Graphiques au clavier | Les infobulles des graphiques Plotly ne s'ouvrent qu'à la souris. Vérifier que l'information reste accessible par le tableau sous le graphique. | à vérifier | |

## 4. Langue de la page : pistes de correction (à décider)

| Option | Principe | Avantages | Inconvénients |
| --- | --- | --- | --- |
| A. Documenter la limite | Garder `lang="en"` et l'écrire dans les limites (écran 7, rapport) | Aucun risque technique | Problème non corrigé pour les lecteurs d'écran |
| B. Corriger au chargement | Un petit script, ajouté par le tableau de bord, remplace `lang="en"` par `lang="fr"` une fois la page chargée | Corrige le problème pour la suite de la navigation ; quelques lignes de code | Repose sur le fonctionnement interne de Streamlit ; la page est d'abord annoncée en anglais pendant un instant ; à vérifier dans le navigateur |
| C. Modifier le fichier de Streamlit | Changer `index.html` dans le paquet installé | Corrige dès le premier affichage | Perdu à chaque réinstallation ; impossible à reproduire proprement pour d'autres |

**Choix du binôme : option B** (D-018), mise en place et vérifiée le 2026-11-30.

## 5. Bilan (à remplir après les vérifications)

| | Nombre |
| --- | --- |
| Règles conformes | |
| Règles non conformes | |
| Corrections faites (avec décision D-0xx) | |
| Limites restantes, reportées dans l'écran 7 et le rapport | |
