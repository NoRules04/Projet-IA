"""Calculs du tableau de bord, sans Streamlit (donc testables).

Les écrans de app/ appellent ces fonctions ; ils ne font que de l'affichage.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class Filtres:
    departements: list[str]
    secteurs: list[str]
    session: int


def rentree_de_session(session: int) -> str:
    """Session du brevet N → année scolaire « N-1-N » (D-005). Ex. 2025 → « 2024-2025 »."""
    return f"{session - 1}-{session}"


PETITS_MOTS = {"et", "de", "du", "des", "la", "le", "les", "sur", "sous", "en"}


def nom_propre(nom: str) -> str:
    """« SEINE-ET-MARNE » → « Seine-et-Marne » (petits mots en minuscules, sauf en tête)."""
    def mot(m: str, premier: bool) -> str:
        return m.lower() if (m.lower() in PETITS_MOTS and not premier) else m.capitalize()

    return " ".join(
        "-".join(mot(m, i == 0 and j == 0) for j, m in enumerate(bloc.split("-")))
        for i, bloc in enumerate(nom.split())
    )


def libelles_departements(df: pd.DataFrame) -> dict[str, str]:
    """{code: « code · Nom »}, ex. {"93": "93 · Seine-Saint-Denis"}, d'après les données."""
    paires = df[["code_departement", "departement"]].dropna().drop_duplicates("code_departement")
    return {
        code: f"{code} · {nom_propre(nom)}"
        for code, nom in sorted(zip(paires["code_departement"], paires["departement"]))
    }


def appliquer_filtres(df: pd.DataFrame, filtres: Filtres, toutes_sessions: bool = False) -> pd.DataFrame:
    """Lignes du département et du secteur choisis ; une seule session sauf si `toutes_sessions`."""
    masque = df["code_departement"].isin(filtres.departements) & df["secteur"].isin(filtres.secteurs)
    if not toutes_sessions:
        masque &= df["annee"] == filtres.session
    return df[masque]


def diagnostic_selection_vide(filtres: Filtres) -> str:
    """Message clair quand les filtres ne renvoient aucun collège."""
    if not filtres.departements:
        return "Aucun département n'est sélectionné : choisissez-en au moins un dans la barre latérale."
    if not filtres.secteurs:
        return "Aucun secteur n'est sélectionné : choisissez « public », « privé » ou les deux dans la barre latérale."
    return (
        "Aucun collège ne correspond à cette combinaison de filtres. "
        "Élargissez la sélection de départements ou de secteurs."
    )


def _court(texte: str, separateur: str) -> str:
    return texte.split(separateur)[0].strip()


def texte_source(sources: list[dict], sessions: list[int]) -> str:
    """Ligne de source à afficher sous chaque chiffre : producteur, jeux, années, licence, date d'accès."""
    sessions = sorted(sessions)
    rentrees = ", ".join(rentree_de_session(s) for s in sessions)
    libelle_sessions = ", ".join(str(s) for s in sessions)
    par_id = {s["id"]: s for s in sources}
    producteurs = sorted({_court(s["producteur"], ",") for s in sources})
    licences = sorted({_court(_court(s["licence"], "("), ",") for s in sources})
    dates = sorted({str(s["date_acces"]) for s in sources})
    pluriel = "s" if len(sessions) > 1 else ""
    return (
        f"Source : {', '.join(producteurs)}, « {par_id['ips_colleges']['nom']} » (rentrée{pluriel} {rentrees}) "
        f"et « {par_id['ivac_colleges']['nom']} » (session{pluriel} {libelle_sessions}). "
        f"{', '.join(licences)}. Consulté le {', '.join(dates)}."
    )


# --- Formatage -----------------------------------------------------------------

def fr(valeur: float | None, decimales: int = 1) -> str:
    """Nombre à la française : 100.9 → « 100,9 » ; -0.14 → « -0,14 » ; manquant → « — »."""
    if valeur is None or pd.isna(valeur):
        return "—"
    return f"{valeur:,.{decimales}f}".replace(",", " ").replace(".", ",")


# --- Corrélations en mots ----------------------------------------------------------------

# Seuils conventionnels de Cohen (1988) sur la valeur absolue de r (D-013).
SEUILS_CORRELATION = [(0.50, "Lien fort"), (0.30, "Lien modéré"), (0.10, "Lien faible"), (0.0, "Lien quasi nul")]


def qualifier_correlation(r: float | None) -> str:
    """« Lien fort (r = 0,73) ». Le mot est choisi sur la valeur ARRONDIE affichée (2 décimales),
    pour que le mot et le chiffre ne se contredisent jamais. Le signe ne change pas le mot."""
    if r is None or pd.isna(r):
        return "Corrélation non calculable"
    arrondi = round(float(r), 2)
    mot = next(m for seuil, m in SEUILS_CORRELATION if abs(arrondi) >= seuil)
    return f"{mot} (r = {fr(arrondi, 2)})"


# --- Écran 2 : vue d'ensemble ---------------------------------------------------------

MIN_POUR_CORRELATION = 10


def vue_ensemble(df: pd.DataFrame, filtres: Filtres, regle: str) -> tuple[pd.DataFrame, dict]:
    """Points de la session choisie (avec `prioritaire`) et chiffres clés de l'écran 2.

    `df` = toute l'académie : la médiane et la règle C sont calculées AVANT les filtres.
    """
    from observatoire.priority import marquer_prioritaires, mediane_ips, seuil_va

    complet = df.assign(prioritaire=marquer_prioritaires(df, regle))
    selection = appliquer_filtres(complet, filtres)
    places = selection.dropna(subset=["ips", "va_taux_reussite_g"])
    n = len(places)
    resume = {
        "session": filtres.session,
        "regle": regle,
        "mediane_ips": float(mediane_ips(df).get(filtres.session)),
        "seuil_va": seuil_va(regle),
        "n_selection": len(selection),
        "n_places": n,
        "n_prioritaires": int(places["prioritaire"].sum()),
        "n_sans_va": int(selection["va_taux_reussite_g"].isna().sum()),
        "r_ips_taux": places["ips"].corr(places["taux_reussite_g"]) if n >= MIN_POUR_CORRELATION else None,
        "r_ips_va": places["ips"].corr(places["va_taux_reussite_g"]) if n >= MIN_POUR_CORRELATION else None,
    }
    return places, resume


# --- Écran 3 : les quatre groupes --------------------------------------------------------

def libelles_groupes(regle: str) -> dict[str, str]:
    """Titres lisibles des groupes selon la règle (seuil 0 pour A et C, -5 pour B)."""
    from observatoire.priority import (
        G_IPS_BAS_VA_OK, G_IPS_HAUT_VA_BASSE, G_IPS_HAUT_VA_OK, G_MANQUANT, G_PRIORITAIRE,
    )

    sous, dessus = ("VA ≤ -5", "VA > -5") if regle == "B" else ("VA négative", "VA positive ou nulle")
    return {
        G_PRIORITAIRE: f"IPS bas · {sous}",
        G_IPS_BAS_VA_OK: f"IPS bas · {dessus}",
        G_IPS_HAUT_VA_BASSE: f"IPS haut · {sous}",
        G_IPS_HAUT_VA_OK: f"IPS haut · {dessus}",
        G_MANQUANT: "Sans valeur ajoutée",
    }


def groupes_selection(df: pd.DataFrame, filtres: Filtres, regle: str) -> dict:
    """Effectifs des groupes pour la sélection et la session choisies (médiane : toute l'académie).

    Règle C : groupes de la session au seuil 0 (comme A) ; `n_repetes` compte, dans le groupe
    « IPS bas · VA négative », les collèges qui y sont aussi à l'autre session (= liste prioritaire).
    """
    from observatoire.priority import GROUPES, G_MANQUANT, G_PRIORITAIRE, classer_session, marquer_prioritaires

    classe = classer_session(df, "B" if regle == "B" else "A")
    classe["prioritaire_c"] = marquer_prioritaires(df, "C")
    selection = appliquer_filtres(classe, filtres)
    effectifs = {g: int((selection["groupe"] == g).sum()) for g in GROUPES}
    deux_sessions = appliquer_filtres(classe, filtres, toutes_sessions=True)
    tableau = (
        pd.crosstab(deux_sessions["annee"], deux_sessions["groupe"]).reindex(columns=GROUPES, fill_value=0)
        if not deux_sessions.empty else pd.DataFrame(columns=GROUPES)
    )
    return {
        "effectifs": effectifs,
        "n_selection": len(selection),
        "n_places": len(selection) - effectifs[G_MANQUANT],
        "n_repetes": int(((selection["groupe"] == G_PRIORITAIRE) & selection["prioritaire_c"]).sum()),
        "tableau": tableau,
    }


def part(n: int, total: int) -> str:
    """« 23 % » ; « — » si le total est nul."""
    return "—" if total == 0 else f"{round(100 * n / total)} %"


# --- Écran 4 : liste prioritaire -------------------------------------------------------

CHOIX_NOMBRE = {"10 premiers": 10, "20 premiers": 20, "Tous": None}


def liste_selection(df: pd.DataFrame, filtres: Filtres) -> pd.DataFrame:
    """Liste de la règle C calculée sur TOUTE l'académie, puis filtrée (département, secteur).

    Le filtre de session ne s'applique pas : la règle porte sur les deux sessions.
    L'ordre de priorité reste celui de l'académie.
    """
    from observatoire.priority import liste_prioritaire

    liste = liste_prioritaire(df)
    garde = liste["code_departement"].isin(filtres.departements) & liste["secteur"].isin(filtres.secteurs)
    return liste[garde].reset_index(drop=True)


def premiers_avec_egalites(liste: pd.DataFrame, n: int | None) -> tuple[pd.DataFrame, int]:
    """Les n premiers de la liste (triée), plus tous ceux à égalité avec le n-ième (D-010).

    Renvoie (lignes gardées, nombre de collèges ajoutés à cause d'une égalité).
    """
    if n is None or n >= len(liste):
        return liste, 0
    seuil = liste["va_moyenne"].iloc[n - 1]
    garde = liste[liste["va_moyenne"] <= seuil]
    return garde, len(garde) - n


def table_liste(liste: pd.DataFrame, sessions: list[int], source: str | None = None) -> pd.DataFrame:
    """Tableau lisible (titres en français) ; avec `source`, ajoute une colonne Source (pour le CSV)."""
    colonnes = {
        "ordre_priorite": "Ordre de priorité (académie)",
        "nom_etablissement": "Collège",
        "commune": "Commune",
        "departement_lisible": "Département",
        "secteur": "Secteur",
        **{f"ips_{a}": f"IPS {a}" for a in sessions},
        **{f"va_{a}": f"Valeur ajoutée {a} (points)" for a in sessions},
        "va_moyenne": "Valeur ajoutée moyenne (points)",
        "uai": "UAI",
    }
    table = liste.assign(
        departement_lisible=liste["code_departement"] + " · " + liste["departement"].map(nom_propre)
    )[list(colonnes)].rename(columns=colonnes)
    if source is not None:
        table["Source"] = source
    return table.reset_index(drop=True)


def csv_liste(table: pd.DataFrame) -> bytes:
    """CSV pour un tableur français : séparateur « ; », virgule décimale, UTF-8 avec BOM (accents dans Excel)."""
    return table.to_csv(sep=";", decimal=",", index=False).encode("utf-8-sig")


# --- Écran 5 : comparaisons ---------------------------------------------------------------

MIN_EFFECTIF = 10  # en dessous, une médiane ou une part n'est pas affichée (trop instable)


def _part(n: int, base: int) -> float:
    return n / base if base >= MIN_EFFECTIF else float("nan")


def comparer_groupes(df: pd.DataFrame, filtres: Filtres, par: str) -> pd.DataFrame:
    """Chiffres clés par groupe : `par` = "code_departement", "secteur" ou "annee".

    Départements et secteurs : session choisie. Sessions : les deux sessions.
    Médiane de l'IPS et règle C : toute l'académie, avant les filtres.
    Une médiane ou une part calculée sur moins de MIN_EFFECTIF collèges vaut NaN.
    """
    from observatoire.priority import ips_bas, marquer_prioritaires

    complet = df.assign(ips_bas=ips_bas(df), propose=marquer_prioritaires(df, "C"))
    selection = appliquer_filtres(complet, filtres, toutes_sessions=(par == "annee"))
    lignes = []
    for groupe, g in selection.groupby(par, sort=True):
        avec_va = g["va_taux_reussite_g"].notna()
        n, n_va, n_bas = len(g), int(avec_va.sum()), int(g["ips_bas"].sum())
        n_proposes = int(g["propose"].sum())
        lignes.append({
            par: groupe,
            "n": n,
            "ips_median": g["ips"].median() if n >= MIN_EFFECTIF else float("nan"),
            "part_ips_bas": _part(n_bas, n),
            "taux_median": g["taux_reussite_g"].median() if n_va >= MIN_EFFECTIF else float("nan"),
            "va_mediane": g["va_taux_reussite_g"].median() if n_va >= MIN_EFFECTIF else float("nan"),
            "n_proposes": n_proposes,
            "part_proposes": _part(n_proposes, n),
            "n_ips_bas": n_bas,
            "part_proposes_parmi_ips_bas": _part(n_proposes, n_bas),
            "n_sans_va": n - n_va,
            "part_sans_va": _part(n - n_va, n),
        })
    return pd.DataFrame(lignes).set_index(par) if lignes else pd.DataFrame()


def stabilite_sessions(df: pd.DataFrame, filtres: Filtres) -> dict:
    """Signe de la VA en 2024 et en 2025, pour les collèges qui ont une VA aux deux sessions."""
    selection = appliquer_filtres(df, filtres, toutes_sessions=True)
    sessions = sorted(int(a) for a in df["annee"].dropna().unique())
    large = selection.pivot(index="uai", columns="annee", values="va_taux_reussite_g").dropna()
    if len(sessions) != 2 or large.empty:
        return {"n": 0}
    a, b = sessions
    neg_a, neg_b = large[a] < 0, large[b] < 0
    return {
        "sessions": sessions,
        "n": len(large),
        "negative_les_deux": int((neg_a & neg_b).sum()),
        "positive_les_deux": int((~neg_a & ~neg_b).sum()),
        "negative_puis_positive": int((neg_a & ~neg_b).sum()),
        "positive_puis_negative": int((~neg_a & neg_b).sum()),
        "change_de_signe": int((neg_a != neg_b).sum()),
        "r": large[a].corr(large[b]) if len(large) >= MIN_EFFECTIF else None,
    }


def pourcent(x: float) -> str:
    """0,522 → « 52 % » ; manquant (effectif trop petit) → « — »."""
    return "—" if x is None or pd.isna(x) else f"{round(100 * x)} %"


def table_comparaison(t: pd.DataFrame, libelles: dict) -> pd.DataFrame:
    """Tableau lisible (textes à la française) à partir de `comparer_groupes`."""
    def points(v):
        return "—" if pd.isna(v) else f"{fr(v, 1).replace(',0', '')} points" if v <= 0 else f"+{fr(v, 1).replace(',0', '')} points"

    lignes = {}
    for groupe, r in t.iterrows():
        lignes[libelles.get(groupe, str(groupe))] = {
            "Collèges": int(r["n"]),
            "IPS médian": fr(r["ips_median"]),
            "Part à IPS bas": pourcent(r["part_ips_bas"]),
            "Taux de réussite médian": "—" if pd.isna(r["taux_median"]) else f"{fr(r['taux_median'])} %",
            "Valeur ajoutée médiane": points(r["va_mediane"]),
            "Collèges proposés": f"{int(r['n_proposes'])} ({pourcent(r['part_proposes'])})",
            "Proposés parmi les IPS bas": pourcent(r["part_proposes_parmi_ips_bas"]),
            "Sans valeur ajoutée": f"{int(r['n_sans_va'])} ({pourcent(r['part_sans_va'])})",
        }
    return pd.DataFrame(lignes).T


# --- Écran 6 : données manquantes ---------------------------------------------------------

MOTIF_ABSENT = "Absent du fichier IVAC"
MOTIF_PETIT = "VA non calculée, moins de 40 candidats"
MOTIF_AUTRE = "VA non calculée, 40 candidats ou plus"
MOTIFS = [MOTIF_ABSENT, MOTIF_PETIT, MOTIF_AUTRE]


def motif_manque(lignes: pd.DataFrame) -> pd.Series:
    """Motif de l'absence de valeur ajoutée, pour des lignes collège × session SANS valeur ajoutée."""
    motif = pd.Series(MOTIF_AUTRE, index=lignes.index, dtype="string")
    motif[lignes["nb_candidats_g"] < 40] = MOTIF_PETIT
    motif[lignes["presence"] == "ips_seul"] = MOTIF_ABSENT
    return motif


def manquants(df: pd.DataFrame, filtres: Filtres) -> dict:
    """Lignes sans VA (deux sessions), par motif, et collèges non classables pour la règle retenue.

    Filtres de département et de secteur appliqués ; le filtre de session ne l'est pas.
    « IPS bas » : sous la médiane de l'académie (toute l'académie), à au moins une session.
    """
    from observatoire.priority import ips_bas

    complet = df.assign(ips_bas=ips_bas(df))
    selection = appliquer_filtres(complet, filtres, toutes_sessions=True)
    sans_va = selection[selection["va_taux_reussite_g"].isna()].copy()
    sans_va["motif"] = motif_manque(sans_va)
    par_session = (
        pd.crosstab(sans_va["annee"], sans_va["motif"]).reindex(columns=MOTIFS, fill_value=0)
        if not sans_va.empty else pd.DataFrame(columns=MOTIFS)
    )
    colleges = (
        sans_va.sort_values("annee")
        .groupby("uai")
        .agg(
            nom_etablissement=("nom_etablissement", "first"),
            commune=("commune", "first"),
            code_departement=("code_departement", "first"),
            departement=("departement", "first"),
            secteur=("secteur", "first"),
            sessions_sans_va=("annee", lambda s: ", ".join(str(int(a)) for a in sorted(s))),
            motifs=("motif", lambda s: " ; ".join(m for m in MOTIFS if m in set(s))),
            nb_candidats=("nb_candidats_g", "max"),
        )
        .reset_index()
    ) if not sans_va.empty else pd.DataFrame()
    if not colleges.empty:
        ips_par_college = selection.groupby("uai").agg(ips_bas=("ips_bas", "any"), ips=("ips", "last"))
        colleges = colleges.join(ips_par_college, on="uai").sort_values(["ips_bas", "ips"], ascending=[False, True])
    return {
        "lignes": len(sans_va),
        "par_session": par_session,
        "colleges": colleges.reset_index(drop=True) if not colleges.empty else colleges,
        "n_colleges": len(colleges),
        "n_absents": int(colleges["motifs"].str.contains(MOTIF_ABSENT).sum()) if not colleges.empty else 0,
        "n_ips_bas": int(colleges["ips_bas"].sum()) if not colleges.empty else 0,
    }


# --- Écran 7 : méthode et limites ---------------------------------------------------------

def lire_decisions(chemin) -> pd.DataFrame:
    """Décisions de DECISIONS.md : code, titre, statut (le bloc « Modèle » est ignoré)."""
    import re
    from pathlib import Path

    texte = Path(chemin).read_text(encoding="utf-8")
    texte = re.sub(r"```.*?```", "", texte, flags=re.S)  # retire le modèle entre ```
    lignes = []
    for bloc in re.split(r"^## ", texte, flags=re.M)[1:]:
        entete = bloc.splitlines()[0]
        m = re.match(r"(D-\d{3})\s+[—-]\s+(.*)", entete)
        if not m:
            continue
        statut = re.search(r"^- Statut\s*:\s*(.+)$", bloc, flags=re.M)
        lignes.append({"Code": m.group(1), "Décision": m.group(2).strip(),
                       "Statut": statut.group(1).strip() if statut else "—"})
    return pd.DataFrame(lignes, columns=["Code", "Décision", "Statut"]).sort_values("Code").reset_index(drop=True)


def table_sources(sources: list[dict], manifeste: dict | None = None) -> pd.DataFrame:
    """Une ligne par source : nom, producteur, lien, licence, date d'accès, période, maille, empreinte."""
    manifeste = manifeste or {}
    lignes = []
    for s in sources:
        m = manifeste.get(s["id"], {})
        lignes.append({
            "Jeu de données": s["nom"],
            "Producteur": s["producteur"],
            "Page": s["page"],
            "Licence": s["licence"],
            "Date d'accès": str(s["date_acces"]),
            "Période": s["periode"],
            "Maille": s["maille"],
            "Téléchargé le": m.get("telecharge_le", "—"),
            "Empreinte SHA-256 (début)": (m.get("sha256") or "—")[:16],
        })
    return pd.DataFrame(lignes)


def lire_manifeste(chemin) -> dict:
    """Contenu de data/raw/manifest.json, ou {} s'il n'existe pas (mode échantillon)."""
    import json
    from pathlib import Path

    chemin = Path(chemin)
    return json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else {}
