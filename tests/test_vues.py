import pandas as pd

from observatoire.config import load_sources
from observatoire.vues import (
    Filtres,
    appliquer_filtres,
    diagnostic_selection_vide,
    libelles_departements,
    rentree_de_session,
    texte_source,
)

DF = pd.DataFrame(
    {
        "uai": ["A", "A", "B", "C"],
        "annee": [2024, 2025, 2025, 2025],
        "code_departement": ["93", "93", "94", "77"],
        "departement": ["SEINE-SAINT-DENIS", "SEINE-SAINT-DENIS", "VAL-DE-MARNE", "SEINE-ET-MARNE"],
        "secteur": ["public", "public", "privé", "public"],
    }
)


def test_rentree_de_session():
    assert rentree_de_session(2025) == "2024-2025"


def test_libelles_departements_tries_et_lisibles():
    assert libelles_departements(DF) == {
        "77": "77 · Seine-et-Marne",
        "93": "93 · Seine-Saint-Denis",
        "94": "94 · Val-de-Marne",
    }


def test_filtres_departement_secteur_session():
    f = Filtres(departements=["93", "94"], secteurs=["public"], session=2025)
    assert appliquer_filtres(DF, f)["uai"].tolist() == ["A"]
    assert appliquer_filtres(DF, f, toutes_sessions=True)["uai"].tolist() == ["A", "A"]


def test_selection_vide_messages():
    assert "Aucun département" in diagnostic_selection_vide(Filtres([], ["public"], 2025))
    assert "Aucun secteur" in diagnostic_selection_vide(Filtres(["93"], [], 2025))
    assert "combinaison" in diagnostic_selection_vide(Filtres(["93"], ["privé"], 2025))


def test_texte_source_contient_annees_licence_et_date():
    texte = texte_source(load_sources(), [2025])
    assert "rentrée 2024-2025" in texte and "session 2025" in texte
    assert "Licence Ouverte v2.0" in texte
    assert "2026-11-13" in texte
    assert "DEPP" in texte
    deux = texte_source(load_sources(), [2025, 2024])
    assert "rentrées 2023-2024, 2024-2025" in deux and "sessions 2024, 2025" in deux


def test_format_francais():
    from observatoire.vues import fr

    assert fr(100.9) == "100,9"
    assert fr(-0.1449, 2) == "-0,14"
    assert fr(1234.5) == "1 234,5"
    assert fr(None) == "—" and fr(float("nan")) == "—"


def test_vue_ensemble_mediane_academie_et_filtres():
    from observatoire.vues import vue_ensemble

    # 10 collèges en 2025 : IPS 80..170 → médiane 125 ; dépts 93 (5 premiers) et 94.
    ips = [80, 90, 100, 110, 120, 130, 140, 150, 160, 170]
    va = [-3, 2, -1, None, 4, -2, 1, 0, -5, 3]
    df = pd.DataFrame({
        "uai": [f"U{i}" for i in range(10)], "annee": 2025, "ips": ips, "va_taux_reussite_g": va,
        "taux_reussite_g": [70 + i for i in range(10)],
        "code_departement": ["93"] * 5 + ["94"] * 5, "secteur": "public",
    })
    df["va_taux_reussite_g"] = df["va_taux_reussite_g"].astype("Float64")
    places, r = vue_ensemble(df, Filtres(["93"], ["public"], 2025), "A")
    assert r["mediane_ips"] == 125.0  # calculée sur toute l'académie, pas sur le 93 seul
    assert r["n_selection"] == 5 and r["n_places"] == 4 and r["n_sans_va"] == 1
    assert sorted(places.loc[places["prioritaire"], "uai"]) == ["U0", "U2"]  # IPS < 125 et VA < 0
    assert r["n_prioritaires"] == 2
    assert r["r_ips_taux"] is None  # moins de 10 collèges : pas de corrélation affichée


def test_correlation_en_mots_seuils_de_cohen():
    from observatoire.vues import qualifier_correlation as q

    assert q(0.73) == "Lien fort (r = 0,73)"
    assert q(-0.28) == "Lien faible (r = -0,28)"
    assert q(-0.14) == "Lien faible (r = -0,14)"
    assert q(0.42) == "Lien modéré (r = 0,42)"
    assert q(0.05) == "Lien quasi nul (r = 0,05)"
    # Bornes : 0,10 / 0,30 / 0,50 appartiennent à la catégorie supérieure.
    assert q(0.10).startswith("Lien faible") and q(-0.30).startswith("Lien modéré") and q(0.50).startswith("Lien fort")
    # Le mot suit le chiffre arrondi affiché : 0,299 s'affiche 0,30 → « modéré », jamais « faible (r = 0,30) ».
    assert q(0.299) == "Lien modéré (r = 0,30)"
    assert q(None) == "Corrélation non calculable" and q(float("nan")) == "Corrélation non calculable"


def _deux_sessions():
    # Médiane 100 chaque année (IPS 80, 90, 110, 120 + un collège sans VA à 100).
    lignes = []
    for annee, vas in [(2024, [-2, 3, -1, 2, None]), (2025, [-4, -1, 1, -3, None])]:
        for uai, ips, va in zip(["A", "B", "C", "D", "E"], [80, 90, 110, 120, 100], vas):
            lignes.append({"uai": uai, "annee": annee, "ips": ips, "va_taux_reussite_g": va,
                           "code_departement": "93", "secteur": "public", "presence": "les_deux",
                           "nom_etablissement": uai, "commune": "X", "departement": "SEINE-SAINT-DENIS"})
    df = pd.DataFrame(lignes)
    df["va_taux_reussite_g"] = df["va_taux_reussite_g"].astype("Float64")
    return df


def test_groupes_selection_regle_c_et_a():
    from observatoire.priority import G_IPS_BAS_VA_OK, G_IPS_HAUT_VA_BASSE, G_IPS_HAUT_VA_OK, G_MANQUANT, G_PRIORITAIRE
    from observatoire.vues import groupes_selection

    f = Filtres(["93"], ["public"], 2025)
    g = groupes_selection(_deux_sessions(), f, "C")
    # 2025 : A (80, -4) et B (90, -1) → IPS bas · VA négative ; C (110, +1) ; D (120, -3) ; E sans VA.
    assert g["effectifs"] == {G_PRIORITAIRE: 2, G_IPS_BAS_VA_OK: 0, G_IPS_HAUT_VA_BASSE: 1,
                              G_IPS_HAUT_VA_OK: 1, G_MANQUANT: 1}
    assert g["n_selection"] == 5 and g["n_places"] == 4
    assert g["n_repetes"] == 1  # seul A est aussi « IPS bas · VA négative » en 2024
    assert g["effectifs"] == groupes_selection(_deux_sessions(), f, "A")["effectifs"]  # même seuil que A
    assert list(g["tableau"].index) == [2024, 2025] and int(g["tableau"].loc[2024].sum()) == 5


def test_groupes_selection_regle_b_et_libelles():
    from observatoire.priority import G_PRIORITAIRE
    from observatoire.vues import groupes_selection, libelles_groupes, part

    g = groupes_selection(_deux_sessions(), Filtres(["93"], ["public"], 2025), "B")
    assert g["effectifs"][G_PRIORITAIRE] == 0  # aucun IPS bas avec VA ≤ -5 en 2025
    assert libelles_groupes("B")[G_PRIORITAIRE] == "IPS bas · VA ≤ -5"
    assert libelles_groupes("C")[G_PRIORITAIRE] == "IPS bas · VA négative"
    assert part(1, 4) == "25 %" and part(0, 0) == "—"


LISTE = pd.DataFrame({
    "ordre_priorite": [1, 2, 3, 4, 5],
    "uai": ["U1", "U2", "U3", "U4", "U5"],
    "nom_etablissement": ["COLLEGE A", "COLLEGE B", "COLLEGE C", "COLLEGE D", "COLLEGE E"],
    "commune": ["X"] * 5,
    "code_departement": ["93", "94", "93", "77", "93"],
    "departement": ["SEINE-SAINT-DENIS", "VAL-DE-MARNE", "SEINE-SAINT-DENIS", "SEINE-ET-MARNE", "SEINE-SAINT-DENIS"],
    "secteur": ["public", "public", "privé", "public", "public"],
    "ips_2024": [80.1, 85.0, 90.0, 95.0, 99.0], "ips_2025": [81.0, 86.0, 91.0, 96.0, 98.5],
    "va_2024": [-12.0, -9.0, -10.0, -8.0, -1.0], "va_2025": [-8.0, -10.0, -9.0, -10.0, -1.0],
    "va_moyenne": [-10.0, -9.5, -9.5, -9.0, -1.0],
})


def test_premiers_avec_egalites_d010():
    from observatoire.vues import premiers_avec_egalites

    garde, ajoutes = premiers_avec_egalites(LISTE, 2)  # la 2e place (-9,5) est partagée avec la 3e
    assert garde["uai"].tolist() == ["U1", "U2", "U3"] and ajoutes == 1
    garde, ajoutes = premiers_avec_egalites(LISTE, 3)
    assert len(garde) == 3 and ajoutes == 0
    assert premiers_avec_egalites(LISTE, None)[0].equals(LISTE)  # « Tous »
    garde, ajoutes = premiers_avec_egalites(LISTE, 20)  # plus que la liste : tout, sans ajout
    assert len(garde) == 5 and ajoutes == 0


def test_table_et_csv_pour_tableur_francais():
    from observatoire.vues import csv_liste, table_liste

    table = table_liste(LISTE, [2024, 2025], source="Source : test")
    assert list(table.columns)[:5] == ["Ordre de priorité (académie)", "Collège", "Commune", "Département", "Secteur"]
    assert "Valeur ajoutée 2025 (points)" in table.columns and table.loc[0, "Département"] == "93 · Seine-Saint-Denis"
    contenu = csv_liste(table)
    assert contenu.startswith(b"\xef\xbb\xbf")  # BOM : accents corrects dans Excel
    texte = contenu.decode("utf-8-sig")
    entete, ligne1 = texte.splitlines()[:2]
    assert entete.startswith("Ordre de priorité (académie);Collège;")
    assert ";80,1;" in ligne1 and ";-10,0;" in ligne1 and ligne1.endswith("Source : test")


def _academie(n_par_dept=12):
    """Petite académie : 2 départements × n collèges × 2 sessions ; 93 plus défavorisé."""
    lignes = []
    for dept, base_ips, va in [("93", 80, 2.0), ("77", 110, -3.0)]:
        for i in range(n_par_dept):
            for annee in (2024, 2025):
                lignes.append({
                    "uai": f"{dept}{i:05d}A", "annee": annee, "code_departement": dept,
                    "secteur": "public" if i < n_par_dept - 2 else "privé",
                    "ips": base_ips + i, "taux_reussite_g": 80.0,
                    "va_taux_reussite_g": None if i == 0 else (va if i % 2 else -va),
                    "nom_etablissement": "X", "commune": "Y", "departement": "Z", "presence": "les_deux",
                })
    df = pd.DataFrame(lignes)
    df["va_taux_reussite_g"] = df["va_taux_reussite_g"].astype("Float64")
    return df


def test_comparer_groupes_par_departement():
    from observatoire.vues import comparer_groupes

    t = comparer_groupes(_academie(), Filtres(["77", "93"], ["public", "privé"], 2025), "code_departement")
    assert list(t.index) == ["77", "93"]
    assert t.loc["93", "n"] == 12 and t.loc["93", "n_sans_va"] == 1
    # Médiane IPS académie = (91 + 110) / 2 = 100,5 : tous les collèges du 93 (80..91) ont un IPS bas.
    assert t.loc["93", "part_ips_bas"] == 1.0 and t.loc["77", "part_ips_bas"] == 0.0
    assert t.loc["93", "ips_median"] == 85.5
    # Aucun collège du 77 n'a d'IPS bas : part parmi IPS bas non calculable (base < 10).
    assert pd.isna(t.loc["77", "part_proposes_parmi_ips_bas"])


def test_comparer_groupes_petit_effectif_non_affiche():
    from observatoire.vues import comparer_groupes

    t = comparer_groupes(_academie(), Filtres(["77", "93"], ["public", "privé"], 2025), "secteur")
    assert t.loc["privé", "n"] == 4  # 2 par département
    assert pd.isna(t.loc["privé", "va_mediane"]) and pd.isna(t.loc["privé", "ips_median"])
    assert not pd.isna(t.loc["public", "va_mediane"])


def test_comparer_sessions_et_stabilite():
    from observatoire.vues import comparer_groupes, stabilite_sessions

    f = Filtres(["77", "93"], ["public", "privé"], 2025)
    t = comparer_groupes(_academie(), f, "annee")
    assert list(t.index) == [2024, 2025] and int(t.loc[2024, "n"]) == 24
    s = stabilite_sessions(_academie(), f)
    assert s["n"] == 22  # 2 collèges sans VA écartés
    assert s["change_de_signe"] == 0  # même VA aux deux sessions dans ces données
    assert s["negative_les_deux"] + s["positive_les_deux"] == 22


def test_table_comparaison_textes_francais():
    from observatoire.vues import comparer_groupes, pourcent, table_comparaison

    t = comparer_groupes(_academie(), Filtres(["77", "93"], ["public", "privé"], 2025), "secteur")
    table = table_comparaison(t, {"public": "Public", "privé": "Privé"})
    assert list(table.index) == ["Privé", "Public"]
    assert table.loc["Privé", "Valeur ajoutée médiane"] == "—"  # moins de 10 collèges
    assert table.loc["Public", "Collèges proposés"].endswith("%)")
    assert pourcent(0.522) == "52 %" and pourcent(float("nan")) == "—"


def test_motif_manque():
    from observatoire.vues import MOTIF_ABSENT, MOTIF_AUTRE, MOTIF_PETIT, motif_manque

    lignes = pd.DataFrame({"presence": ["ips_seul", "les_deux", "les_deux", "les_deux"],
                           "nb_candidats_g": [None, 26, 40, 183]})
    lignes["nb_candidats_g"] = lignes["nb_candidats_g"].astype("Int64")
    assert motif_manque(lignes).tolist() == [MOTIF_ABSENT, MOTIF_PETIT, MOTIF_AUTRE, MOTIF_AUTRE]  # 40 → « 40 ou plus »


def test_manquants_colleges_et_motifs():
    from observatoire.vues import MOTIF_ABSENT, MOTIF_PETIT, manquants

    df = _academie()  # le collège n° 0 de chaque département n'a pas de VA (2 sessions)
    df.loc[(df["uai"] == "9300000A"), "presence"] = "ips_seul"
    df["nb_candidats_g"] = 30
    m = manquants(df, Filtres(["77", "93"], ["public", "privé"], 2025))
    assert m["lignes"] == 4 and m["n_colleges"] == 2 and m["n_absents"] == 1
    assert m["par_session"].loc[2025, MOTIF_ABSENT] == 1 and m["par_session"].loc[2025, MOTIF_PETIT] == 1
    c = m["colleges"].set_index("uai")
    assert c.loc["9300000A", "sessions_sans_va"] == "2024, 2025"
    assert bool(c.loc["9300000A", "ips_bas"]) and not bool(c.loc["7700000A", "ips_bas"])
    assert m["n_ips_bas"] == 1
    assert list(m["colleges"]["uai"])[0] == "9300000A"  # les IPS bas d'abord


def test_lire_decisions_du_depot():
    from observatoire.config import ROOT
    from observatoire.vues import lire_decisions

    d = lire_decisions(ROOT / "DECISIONS.md")
    assert d["Code"].tolist()[:2] == ["D-001", "D-002"]  # triées, modèle « D-XXX » ignoré
    assert "D-XXX" not in d["Code"].tolist()
    assert d["Code"].is_unique
    assert (d["Statut"] != "—").all()  # chaque décision a un statut
    assert d.loc[d["Code"] == "D-009", "Décision"].iloc[0].startswith("Règle de priorité")


def test_table_sources_et_manifeste_absent(tmp_path):
    from observatoire.vues import lire_manifeste, table_sources

    assert lire_manifeste(tmp_path / "absent.json") == {}
    t = table_sources(load_sources(), {"ips_colleges": {"telecharge_le": "2026-11-13T16:42:48+00:00", "sha256": "7ae96dec710116a69b15"}})
    assert len(t) == 2 and t.loc[0, "Empreinte SHA-256 (début)"] == "7ae96dec710116a6"
    assert t.loc[1, "Téléchargé le"] == "—"
    assert all(t["Licence"].str.startswith("Licence Ouverte v2.0"))
