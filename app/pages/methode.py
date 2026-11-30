"""Écran 7 — Méthode et limites : sources, licence, dates, décisions, ce que l'outil ne permet pas de conclure."""

import streamlit as st

import commun
from observatoire.config import RAW, ROOT, load_sources
from observatoire.priority import liste_prioritaire, mediane_ips, non_classables
from observatoire.vues import fr, lire_decisions, lire_manifeste, qualifier_correlation, table_sources

df = commun.donnees_ou_arret()
sessions = sorted(int(a) for a in df["annee"].unique())
derniere = sessions[-1]
sessions_txt = " et ".join(str(s) for s in sessions)

st.title("Méthode et limites : d'où viennent les chiffres, et ce qu'ils ne disent pas")
st.caption("Cet écran décrit toute l'académie : les filtres de la barre latérale ne s'y appliquent pas.")

# --- 1. Sources ----------------------------------------------------------------------------
st.header("1. Les sources")
st.dataframe(
    table_sources(load_sources(), lire_manifeste(RAW / "manifest.json")),
    hide_index=True, width="stretch",
    column_config={"Page": st.column_config.LinkColumn("Page")},
)
st.markdown(
    "- Les deux jeux sont publiés par la **DEPP** (direction statistique du ministère de l'Éducation nationale), "
    "sous **Licence Ouverte v2.0** : réutilisation libre, à condition de citer la source.\n"
    "- Pour l'IPS, data.gouv.fr affiche « licence non spécifiée » ; la fiche du producteur indique la Licence "
    "Ouverte v2.0. L'écart est signalé dans `sources.yaml` et dans la data card.\n"
    "- L'**empreinte SHA-256** identifie le fichier exact utilisé : si le ministère publie une mise à jour, "
    "l'empreinte change et les chiffres peuvent changer."
)

# --- 2. Méthode ----------------------------------------------------------------------------
st.header("2. La méthode, étape par étape")
st.markdown(
    f"""
1. **Collecte** : téléchargement des deux fichiers nationaux, date et empreinte enregistrées.
2. **Nettoyage** : garder l'académie de Créteil (code 24), mettre chaque colonne au bon type, harmoniser le secteur
   (« public » / « privé ») et l'année (la rentrée 2024-2025 correspond à la session 2025 du brevet).
3. **Jointure** : relier les deux fichiers par l'identifiant du collège (UAI) et la session, en gardant les collèges
   présents dans un seul fichier (ils sont signalés, pas supprimés).
4. **Contrôles qualité** : doublons, format des identifiants, valeurs plausibles, valeurs manquantes ; le traitement
   s'arrête si un contrôle bloquant échoue.
5. **Règle de priorité** : IPS sous la médiane des collèges de l'académie ({fr(float(mediane_ips(df).get(derniere)))} en
   {derniere}) **et** valeur ajoutée négative aux sessions {sessions_txt}.
6. **Tableau de bord** : chaque écran recalcule ses chiffres à partir du même fichier préparé.
"""
)

# --- 3. Résultat, corrélation, hypothèse, causalité --------------------------------------------
st.header("3. Résultat, corrélation, hypothèse, causalité : ne pas les confondre")
d = df[df["annee"] == derniere].dropna(subset=["va_taux_reussite_g"])
r_taux = d["ips"].corr(d["taux_reussite_g"]) if len(d) >= 10 else None
r_va = d["ips"].corr(d["va_taux_reussite_g"]) if len(d) >= 10 else None
nc = non_classables(df)
exemples = {
    "Nature": ["Résultat", "Corrélation", "Hypothèse", "Causalité"],
    "Ce que c'est": [
        "Un chiffre mesuré dans les données.",
        "Deux mesures qui varient ensemble.",
        "Une explication plausible, pas vérifiée.",
        "Une chose qui en provoque une autre.",
        ],
    "Exemple dans cet observatoire": [
        f"{len(liste_prioritaire(df))} collèges remplissent la règle de priorité ; {len(nc)} n'ont pas de valeur "
        "ajoutée à au moins une session.",
        f"Session {derniere} : IPS et taux de réussite brut, {qualifier_correlation(r_taux).lower()} ; "
        f"IPS et valeur ajoutée, {qualifier_correlation(r_va).lower()}.",
        "Les collèges absents du fichier de valeur ajoutée ont probablement moins de 20 élèves présents au brevet "
        "(règle de publication de la DEPP), mais ce n'est pas vérifiable collège par collège.",
        "Aucune affirmée. L'outil ne dit pas pourquoi un collège a une valeur ajoutée négative, ni si un "
        "accompagnement l'améliorerait.",
    ],
}
st.dataframe(exemples, hide_index=True, width="stretch")
commun.source(sessions)

# --- 4. Limites et biais ----------------------------------------------------------------------
st.header("4. Ce que l'outil ne permet pas de conclure")
st.markdown(
    f"""
- **Pas de cause.** Un écart entre résultats constatés et attendus est un constat ; ses raisons demandent une
  analyse sur le terrain. Le lien entre milieu social et résultats est une corrélation.
- **Pas d'effet d'un accompagnement.** L'outil aide à choisir où regarder ; il ne prédit pas l'effet d'un dispositif.
- **Pas de jugement sur les collèges.** L'ordre de priorité sert à décider par où commencer, pas à juger.
- **Deux sessions seulement** ({sessions_txt}) : pas de tendance longue, et la valeur ajoutée varie d'une année à l'autre.
- **Des collèges non classables** : {len(nc)} collèges n'ont pas de valeur ajoutée à au moins une session (petits
  effectifs, informations incomplètes) ; ils ne sont ni proposés ni écartés.
- **Un biais public / privé** : très peu de collèges privés ont un IPS bas, et leur valeur ajoutée manque plus
  souvent ; la liste concerne presque uniquement le public.
- **La série générale seulement** : la valeur ajoutée n'existe pas pour la série professionnelle du brevet.
- **Les petits écarts ne sont pas significatifs** : la valeur ajoutée est publiée en points entiers, et un écart de
  2 points est jugé « trop faible pour en tirer des conclusions » par la DEPP.
- **Hors périmètre** : les autres académies, les collèges hors contrat, les lycées et les écoles.
"""
)

# --- 5. Décisions -------------------------------------------------------------------------------
st.header("5. Les décisions qui ont façonné l'outil")
st.markdown(
    "Chaque choix important est tracé dans le fichier `DECISIONS.md` du dépôt, avec ses options, sa justification "
    "et sa preuve. Le code (D-001, D-002…) permet de retrouver l'entrée complète."
)
st.dataframe(lire_decisions(ROOT / "DECISIONS.md"), hide_index=True, width="stretch")

# --- 6. Reproduire ---------------------------------------------------------------------------------
st.header("6. Refaire les calculs")
st.markdown(
    "Tout le code est public : **https://github.com/NoRules04/Projet-IA**. Le fichier `README.md` explique comment "
    "tout relancer ; les commandes principales sont :"
)
st.code(
    "pip install -r requirements.txt\n"
    "python -m observatoire.pipeline      # télécharge, nettoie, contrôle, calcule la liste\n"
    "python -m pytest                     # vérifie les calculs\n"
    "streamlit run app/app.py             # ouvre ce tableau de bord",
    language="bash",
)

# --- Crédits -----------------------------------------------------------------------------------------
st.divider()
st.markdown(f"**{commun.CREDITS}.**")
st.caption(
    "Projet du module PRJ450 « Projet IA – Visualisation de données avancée ». "
    "L'usage d'outils d'IA générative pendant le projet est déclaré dans le fichier `AI_USAGE.md` du dépôt."
)
commun.source(sessions)
