"""Écran 5 — Comparaisons : départements, public et privé, sessions 2024 et 2025."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import commun
from observatoire.vues import (
    MIN_EFFECTIF,
    appliquer_filtres,
    comparer_groupes,
    fr,
    libelles_departements,
    qualifier_correlation,
    stabilite_sessions,
    table_comparaison,
)

df = commun.donnees_ou_arret()
filtres = commun.filtres_courants()
session = filtres.session
sessions = sorted(int(a) for a in df["annee"].unique())

st.title("Comparaisons : départements, public et privé, sessions 2024 et 2025")
st.markdown(
    "Cet écran compare des **groupes de collèges**. Les écarts décrivent des situations ; ils ne disent pas "
    "pourquoi elles diffèrent. Une médiane ou une part calculée sur moins de "
    f"{MIN_EFFECTIF} collèges n'est pas affichée (« — ») : elle serait trop instable."
)
commun.selection_ou_arret(df)

LIB_DEP = libelles_departements(df)
LIB_SECTEUR = {"public": "Public", "privé": "Privé"}
LIB_SESSION = {a: f"Session {a}" for a in sessions}


def distribution_va(selection, par, libelles, titre_axe):
    """Boîtes à moustaches de la valeur ajoutée par groupe (groupes d'au moins MIN_EFFECTIF collèges avec VA)."""
    fig = go.Figure()
    affiches = []
    for groupe in sorted(selection[par].dropna().unique(), reverse=True):
        va = selection.loc[selection[par] == groupe, "va_taux_reussite_g"].dropna()
        if len(va) < MIN_EFFECTIF:
            continue
        affiches.append(groupe)
        fig.add_trace(go.Box(
            x=va, name=libelles.get(groupe, str(groupe)), orientation="h", boxpoints="outliers",
            marker=dict(color=commun.MARQUE_PRIORITAIRE, size=6), line=dict(color=commun.MARQUE_PRIORITAIRE, width=1.5),
            fillcolor="rgba(42,120,214,0.15)",
            hovertemplate="%{x:+.0f} points<extra>%{fullData.name}</extra>",
        ))
    if not affiches:
        return None
    fig.add_vline(x=0, line=dict(color=commun.GRIS, width=1.5, dash="dash"))
    fig.add_annotation(x=0, y=1.0, yref="paper", yanchor="bottom", showarrow=False,
                       text="VA = 0 : conforme à l'attendu", font=dict(color=commun.ENCRE, size=12))
    fig.update_layout(
        height=110 + 70 * len(affiches), margin=dict(l=10, r=20, t=40, b=50), plot_bgcolor="white",
        showlegend=False, xaxis=dict(title=titre_axe, gridcolor="#ececec", zeroline=False, automargin=True),
        yaxis=dict(automargin=True),
    )
    return fig


AIDE_BOITE = (
    "*Comment lire une boîte : le trait au milieu est la **médiane** ; la boîte contient la moitié des collèges "
    "du groupe ; les moustaches s'étendent vers les valeurs plus éloignées ; les points isolés sont des collèges "
    "aux valeurs inhabituelles. Survolez une boîte pour voir ses valeurs.*"
)
titre_axe = "Valeur ajoutée du taux de réussite (points)"

# --- 1. Départements ------------------------------------------------------------------
st.header(f"1. Les trois départements — session {session}")
t_dep = comparer_groupes(df, filtres, "code_departement")
if len(t_dep) < 2:
    st.info("Sélectionnez au moins deux départements dans la barre latérale pour les comparer.")
else:
    st.dataframe(table_comparaison(t_dep, LIB_DEP), width="stretch")
    commun.source([session])
    va = t_dep["va_mediane"].dropna()
    ips = t_dep["ips_median"].dropna()
    if len(va) >= 2 and len(ips) >= 2:
        st.markdown(
            f"**Lecture.** L'IPS médian le plus bas est celui de **{LIB_DEP[ips.idxmin()]}** ({fr(ips.min())}). "
            f"La valeur ajoutée médiane la plus basse est celle de **{LIB_DEP[va.idxmin()]}** "
            f"({fr(va.min(), 0)} points), la plus haute celle de **{LIB_DEP[va.idxmax()]}** ({fr(va.max(), 0)} points). "
            "Un département aux élèves plus défavorisés n'a donc pas forcément des résultats plus éloignés de "
            "l'attendu. La colonne « Proposés parmi les IPS bas » montre quelle part des collèges à IPS bas "
            "remplit aussi la condition de valeur ajoutée."
        )
    fig = distribution_va(appliquer_filtres(df, filtres), "code_departement", LIB_DEP, titre_axe)
    if fig is not None:
        st.plotly_chart(fig, width="stretch")
        st.markdown(AIDE_BOITE)

# --- 2. Public et privé -------------------------------------------------------------------
st.header(f"2. Public et privé — session {session}")
t_sect = comparer_groupes(df, filtres, "secteur")
if len(t_sect) < 2:
    st.info("Sélectionnez les deux secteurs (public et privé) dans la barre latérale pour les comparer.")
else:
    st.dataframe(table_comparaison(t_sect, LIB_SECTEUR), width="stretch")
    st.markdown(
        "**Lecture prudente.** Les deux secteurs n'accueillent pas les mêmes publics : très peu de collèges privés "
        "ont un IPS sous la médiane de l'académie, et la valeur ajoutée y est plus souvent **manquante** "
        "(colonne « Sans valeur ajoutée »). La comparaison de la valeur ajoutée entre public et privé ne porte donc "
        "que sur une partie des collèges privés. C'est pourquoi la liste prioritaire compte presque uniquement des "
        "collèges publics : c'est une conséquence des données, pas un choix."
    )
    fig = distribution_va(appliquer_filtres(df, filtres), "secteur", LIB_SECTEUR, titre_axe)
    if fig is not None:
        st.plotly_chart(fig, width="stretch")

# --- 3. Sessions 2024 et 2025 ---------------------------------------------------------------
st.header(f"3. Sessions {' et '.join(str(s) for s in sessions)}")
st.caption("Ce bloc utilise les deux sessions : le filtre « Session du brevet » ne s'y applique pas.")
t_ses = comparer_groupes(df, filtres, "annee")
if len(t_ses) < 2:
    st.info("Une seule session est disponible : pas de comparaison possible.")
else:
    st.dataframe(table_comparaison(t_ses, LIB_SESSION), width="stretch")
    st.caption("« Collèges proposés » est identique aux deux sessions : la règle retenue exige les deux.")
    s = stabilite_sessions(df, filtres)
    if s["n"]:
        a, b = s["sessions"]
        st.subheader("Un même collège d'une session à l'autre")
        matrice = {
            f"VA négative en {b}": [s["negative_les_deux"], s["positive_puis_negative"]],
            f"VA positive ou nulle en {b}": [s["negative_puis_positive"], s["positive_les_deux"]],
        }
        st.dataframe(
            pd.DataFrame(matrice, index=[f"VA négative en {a}", f"VA positive ou nulle en {a}"]), width="stretch"
        )
        st.markdown(
            f"**Lecture.** Sur les {s['n']} collèges qui ont une valeur ajoutée aux deux sessions, "
            f"**{s['change_de_signe']} changent de signe** d'une session à l'autre "
            f"({s['negative_puis_positive']} passent de négatif à positif ou nul, "
            f"{s['positive_puis_negative']} font l'inverse)."
        )
        if s["r"] is None:
            st.markdown("Trop peu de collèges (moins de 10) pour mesurer le lien entre les deux sessions.")
        elif s["change_de_signe"] == 0:
            st.markdown(
                f"Le lien entre les deux sessions est qualifié de **{qualifier_correlation(s['r']).lower()}**, et "
                "aucun collège de la sélection ne change de signe."
            )
        else:
            lien = qualifier_correlation(s["r"])
            st.markdown(
                f"Le lien entre les deux sessions est qualifié de **{lien.lower()}** selon les seuils usuels, mais il "
                f"**reste loin d'un lien parfait** (r = 1) : {s['change_de_signe']} collèges sur {s['n']} changent de "
                "signe. La valeur ajoutée d'une seule année ne suffit donc pas à savoir si un collège est durablement "
                "en difficulté. **C'est la raison de la règle retenue** : une valeur ajoutée négative **aux deux sessions**."
            )
    fig = distribution_va(appliquer_filtres(df, filtres, toutes_sessions=True), "annee", LIB_SESSION, titre_axe)
    if fig is not None:
        st.plotly_chart(fig, width="stretch")

st.divider()
st.caption(f"Blocs 1 et 2 : session {session}. Bloc 3 : sessions {' et '.join(str(x) for x in sessions)}.")
commun.source(sessions)
