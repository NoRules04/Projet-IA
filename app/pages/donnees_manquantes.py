"""Écran 6 — Données manquantes : collèges sans valeur ajoutée, et pourquoi."""

import streamlit as st

import commun
from observatoire.config import load_sources
from observatoire.vues import (
    MOTIF_ABSENT,
    MOTIF_AUTRE,
    MOTIF_PETIT,
    comparer_groupes,
    csv_liste,
    libelles_departements,
    manquants,
    nom_propre,
    pourcent,
    texte_source,
)

df = commun.donnees_ou_arret()
filtres = commun.filtres_courants()
session = filtres.session
sessions = sorted(int(a) for a in df["annee"].unique())
sessions_txt = " et ".join(str(s) for s in sessions)

st.title("Données manquantes : les collèges sans valeur ajoutée, et pourquoi")
st.markdown(
    "Certains collèges n'ont pas de valeur ajoutée pour une session ou pour les deux. On ne peut donc pas leur "
    "appliquer la règle de priorité : ils ne sont **ni proposés, ni écartés**. Cet écran les **compte et les montre** "
    "au lieu de les laisser disparaître."
)
st.caption(
    f"Cet écran porte sur les deux sessions ({sessions_txt}), sauf le bloc « Qui est concerné ? ». "
    "Les filtres de département et de secteur s'appliquent."
)

commun.selection_ou_arret(df, toutes_sessions=True)
m = manquants(df, filtres)

c1, c2, c3 = st.columns(3)
c1.metric("Collèges sans valeur ajoutée à au moins une session", m["n_colleges"])
c2.metric("dont absents du fichier IVAC", m["n_absents"])
c3.metric("dont collèges à IPS bas", m["n_ips_bas"], help="IPS sous la médiane de l'académie à au moins une session.")
commun.source(sessions)

if m["n_colleges"] == 0:
    st.success("Tous les collèges de la sélection ont une valeur ajoutée aux deux sessions.", icon="✅")
    st.stop()

# --- Pourquoi ------------------------------------------------------------------------------------
st.header("Pourquoi la valeur ajoutée manque")
tableau = m["par_session"].copy()
tableau.index = [f"Session {a}" for a in tableau.index]
tableau["Total"] = tableau.sum(axis=1)
tableau.columns.name = None
st.dataframe(tableau, width="stretch")
st.caption("Nombre de lignes collège × session sans valeur ajoutée, par motif.")
st.markdown(
    f"""
- **{MOTIF_ABSENT}** : le collège figure dans le fichier IPS mais pas dans celui des indicateurs de valeur ajoutée.
  Selon le guide méthodologique de la DEPP, la fiche d'un collège n'est pas publiée si **moins de 20 élèves** sont
  présents au brevet en série générale. C'est l'explication **probable**, mais elle ne peut pas être vérifiée collège
  par collège avec les données publiées.
- **{MOTIF_PETIT}** : la DEPP ne calcule pas la valeur ajoutée sous 40 candidats, car elle serait trop instable.
  Explication **documentée** par le guide.
- **{MOTIF_AUTRE}** : la DEPP ne calcule pas non plus la valeur ajoutée quand moins de 75 % des scores d'entrée en
  6e ou des professions des parents sont retrouvés. C'est l'explication **probable** ; la DEPP ne précise pas le
  motif collège par collège.
"""
)

# --- Qui est concerné -------------------------------------------------------------------------------
st.header(f"Qui est concerné ? Session {session}")
LIB_DEP = libelles_departements(df)
col_s, col_d = st.columns(2)
for colonne, par, libelles, titre in [
    (col_s, "secteur", {"public": "Public", "privé": "Privé"}, "Par secteur"),
    (col_d, "code_departement", LIB_DEP, "Par département"),
]:
    t = comparer_groupes(df, filtres, par)
    if t.empty:
        continue
    colonne.markdown(f"**{titre}**")
    colonne.dataframe(
        {
            "Groupe": [libelles.get(g, str(g)) for g in t.index],
            "Collèges": [int(n) for n in t["n"]],
            "Sans valeur ajoutée": [int(n) for n in t["n_sans_va"]],
            "Part": [pourcent(p) for p in t["part_sans_va"]],
        },
        hide_index=True, width="stretch",
    )
st.markdown(
    "**Lecture.** Les manques ne sont pas répartis au hasard : ils touchent **beaucoup plus le privé** que le public. "
    "La valeur ajoutée du privé est donc moins bien connue, et toute comparaison public / privé ne porte que sur une "
    "partie des collèges privés. C'est un **biais** à garder en tête."
)

# --- Que faire ------------------------------------------------------------------------------------
st.header("Que faire de ces collèges ?")
st.markdown(
    f"Ces collèges ne peuvent être ni proposés ni écartés par la règle. **{m['n_ips_bas']} d'entre eux accueillent des "
    "élèves de milieux plutôt défavorisés** (IPS sous la médiane de l'académie) : pour eux, la décision demande "
    "d'autres informations que celles de cet observatoire. La liste ci-dessous les présente en premier."
)

liste = m["colleges"]
table = liste.assign(
    departement_lisible=liste["code_departement"] + " · " + liste["departement"].map(nom_propre),
    ips_bas_txt=liste["ips_bas"].map({True: "oui", False: "non"}),
)[["nom_etablissement", "commune", "departement_lisible", "secteur", "ips", "ips_bas_txt",
   "sessions_sans_va", "motifs", "nb_candidats", "uai"]].rename(columns={
    "nom_etablissement": "Collège", "commune": "Commune", "departement_lisible": "Département", "secteur": "Secteur",
    "ips": "IPS (dernière session)", "ips_bas_txt": "IPS bas", "sessions_sans_va": "Sessions sans valeur ajoutée",
    "motifs": "Motif(s)", "nb_candidats": "Candidats (si connus)", "uai": "UAI",
})
table["Candidats (si connus)"] = table["Candidats (si connus)"].round().astype("Int64")  # 131 et non 131,0
st.dataframe(
    table, hide_index=True, width="stretch",
    column_config={
        "IPS (dernière session)": st.column_config.NumberColumn(format="%.1f"),
        "Candidats (si connus)": st.column_config.NumberColumn(format="%d"),
    },
)
st.download_button(
    "Télécharger cette liste (CSV)",
    data=csv_liste(table.assign(Source=texte_source(load_sources(), sessions))),
    file_name="colleges_sans_valeur_ajoutee_creteil.csv",
    mime="text/csv",
    icon="⬇️",
)

st.divider()
st.caption(f"Bloc « Qui est concerné ? » : session {session}. Autres blocs : sessions {sessions_txt}.")
commun.source(sessions)
