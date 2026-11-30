"""Le tableau de bord s'exécute sans erreur et affiche des messages clairs (Streamlit AppTest)."""

import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP))
import commun  # noqa: E402


def lancer() -> AppTest:
    return AppTest.from_file(str(APP / "app.py"), default_timeout=60).run()


@pytest.fixture
def donnees_presentes():
    if not commun.OUTPUT_CSV.exists():
        pytest.skip("Lancer d'abord `python -m observatoire.pipeline --sample`.")


@pytest.fixture
def academie_fictive(monkeypatch, tmp_path):
    """36 collèges fictifs (3 départements × 12), 2 sessions ; 12 remplissent la règle de priorité.

    IPS 80 à 124 par pas de 4 dans chaque département → médiane 102 ; les 4 premiers de chaque
    département (IPS 80 à 92) ont une VA de -3 aux deux sessions (même VA moyenne : égalité).
    Les autres alternent de signe entre 2024 et 2025 ; le dernier n'a pas de VA.
    """
    import pandas as pd

    lignes = []
    noms = {"77": "SEINE-ET-MARNE", "93": "SEINE-SAINT-DENIS", "94": "VAL-DE-MARNE"}
    for dept, nom_dept in noms.items():
        for i in range(12):
            for annee in (2024, 2025):
                if i < 4:
                    va = -3.0
                elif i == 11:
                    va = None
                else:
                    va = (2.0 if i % 2 else -1.0) if annee == 2024 else (-1.0 if i % 2 else 2.0)
                lignes.append({
                    "uai": f"{dept}{i:05d}X", "annee": annee, "nom_etablissement": f"COLLEGE FICTIF {dept}-{i}",
                    "commune": "COMMUNE FICTIVE", "code_commune": f"{dept}001", "code_departement": dept,
                    "departement": nom_dept, "secteur": "public" if i % 3 else "privé",
                    "ips": 80.0 + 4 * i, "ecart_type_ips": 25.0, "nb_candidats_g": 60 if va is not None else 30,
                    "taux_reussite_g": 85.0, "va_taux_reussite_g": va,
                    "presence": "les_deux",
                })
    chemin = tmp_path / "observatoire.csv"
    pd.DataFrame(lignes).to_csv(chemin, index=False)
    monkeypatch.setattr(commun, "OUTPUT_CSV", chemin)
    return chemin


def test_accueil_s_affiche_sans_erreur(donnees_presentes):
    at = lancer()
    assert not at.exception
    assert at.title[0].value.startswith("Quels collèges accompagner en priorité")
    assert any("Licence Ouverte v2.0" in c.value for c in at.caption)  # la source est affichée
    assert len(at.sidebar.multiselect) == 2 and len(at.sidebar.radio) == 1  # filtres présents


def test_fichier_absent_message_clair(monkeypatch, tmp_path):
    monkeypatch.setattr(commun, "OUTPUT_CSV", tmp_path / "absent.csv")
    at = lancer()
    assert not at.exception
    assert any("introuvables" in e.value and "observatoire.pipeline" in e.value for e in at.error)


def test_vocabulaire_sans_classement(donnees_presentes):
    """Charte : on parle de priorité d'accompagnement, jamais de classement ni de mauvais collèges."""
    at = lancer()
    texte = " ".join(m.value for m in at.markdown).lower()
    assert "priorité d'accompagnement" in texte
    for interdit in ["palmarès", "mauvais collège", "meilleurs collèges", "classement des"]:
        assert interdit not in texte


def test_accueil_sans_code_interne_et_avec_bouton_liste(donnees_presentes):
    at = lancer()
    texte = " ".join(m.value for m in at.markdown)
    assert "D-0" not in texte  # les codes de décision sont réservés à l'écran Méthode et limites
    assert any(b.label == "Voir la liste prioritaire" for b in at.button)


def ouvrir(page: str) -> AppTest:
    at = AppTest.from_file(str(APP / "app.py"), default_timeout=60).run()
    at.switch_page(page)
    return at.run()


def test_vue_ensemble_s_affiche_avec_les_trois_regles(donnees_presentes):
    at = ouvrir("pages/vue_ensemble.py")
    assert not at.exception
    assert at.title[0].value.startswith("Vue d'ensemble")
    for regle in ["C", "A", "B"]:
        at.radio(key="regle_vue_ensemble").set_value(regle).run()
        assert not at.exception, regle
        assert [m.label for m in at.metric][:4] == [
            "Collèges dans la sélection", "Placés sur le graphique", "Dans la zone prioritaire", "Sans valeur ajoutée",
        ]
        assert any("Source : DEPP" in c.value for c in at.caption)


def test_vue_ensemble_aucun_departement_message_clair(donnees_presentes):
    from observatoire.vues import Filtres

    # AppTest exécute l'écran sans repasser par app.py : on fixe les filtres directement.
    at = AppTest.from_file(str(APP / "app.py"), default_timeout=60).run()
    at.switch_page("pages/vue_ensemble.py")
    at.session_state["filtres"] = Filtres(departements=[], secteurs=["public", "privé"], session=2025)
    at.run()
    assert not at.exception
    assert any("Aucun département" in w.value for w in at.warning)


def _sources(at) -> int:
    return sum(c.value.startswith("Source :") for c in at.caption)


def test_vue_ensemble_deux_sources_et_correlations_en_mots(donnees_presentes):
    at = ouvrir("pages/vue_ensemble.py")
    assert _sources(at) == 2  # une sous les chiffres clés, une en bas de page
    valeurs = [m.value for m in at.metric if m.label.startswith("IPS et")]
    if valeurs:  # absentes si moins de 10 collèges (échantillon)
        assert all(v.startswith("Lien ") and "(r = " in v for v in valeurs)


def test_groupes_s_affiche_avec_les_trois_regles(donnees_presentes):
    at = ouvrir("pages/groupes.py")
    assert not at.exception
    assert at.title[0].value.startswith("Les quatre groupes")
    for regle in ["C", "A", "B"]:
        at.radio(key="regle_groupes").set_value(regle).run()
        assert not at.exception, regle
        assert _sources(at) == 2
        assert len(at.metric) == 4  # les quatre cases


def test_groupes_aucun_secteur_message_clair(donnees_presentes):
    from observatoire.vues import Filtres

    at = AppTest.from_file(str(APP / "app.py"), default_timeout=60).run()
    at.switch_page("pages/groupes.py")
    at.session_state["filtres"] = Filtres(departements=["93"], secteurs=[], session=2025)
    at.run()
    assert not at.exception
    assert any("Aucun secteur" in w.value for w in at.warning)


def test_liste_prioritaire_choix_du_nombre_et_telechargement(academie_fictive):
    at = ouvrir("pages/liste_prioritaire.py")
    assert not at.exception
    assert [m.value for m in at.metric] == ["12", "12"]  # sélection et académie
    assert any("Égalité autour de la 10e place" in i.value and "12 collèges" in i.value for i in at.info)
    assert at.title[0].value.startswith("Liste prioritaire")
    assert _sources(at) == 2
    for choix in ["10 premiers", "20 premiers", "Tous"]:
        at.radio(key="nombre_liste").set_value(choix).run()
        assert not at.exception, choix
    texte = " ".join(m.value for m in at.markdown).lower()
    assert "ordre de priorité" in texte and "palmarès" not in texte and "mauvais collège" not in texte
    boutons = at.get("download_button")
    assert [b.proto.label for b in boutons] == ["Télécharger la liste affichée (CSV)"]


def test_liste_prioritaire_selection_sans_college_eligible(donnees_presentes):
    from observatoire.vues import Filtres, liste_selection
    import pandas as pd

    df = pd.read_csv(commun.OUTPUT_CSV, dtype={"uai": str, "code_departement": str, "code_commune": str})
    # Seine-et-Marne, privé : aucun collège éligible (vraies données au 2026-11-14 et échantillon).
    f = Filtres(departements=["77"], secteurs=["privé"], session=2025)
    assert liste_selection(df, f).empty
    at = AppTest.from_file(str(APP / "app.py"), default_timeout=60).run()
    at.switch_page("pages/liste_prioritaire.py")
    at.session_state["filtres"] = f
    at.run()
    assert not at.exception
    assert any("ne remplit la règle" in w.value for w in at.warning)


def test_accueil_bouton_actif_mene_a_la_liste(donnees_presentes):
    at = lancer()
    bouton = [b for b in at.button if b.label == "Voir la liste prioritaire"][0]
    assert not bouton.disabled
    bouton.click().run()
    assert not at.exception
    assert at.title[0].value.startswith("Liste prioritaire")


def test_comparaisons_s_affiche_trois_blocs_deux_sources(donnees_presentes):
    at = ouvrir("pages/comparaisons.py")
    assert not at.exception
    assert at.title[0].value.startswith("Comparaisons")
    assert len(at.header) == 3
    assert _sources(at) == 2
    texte = " ".join(m.value for m in at.markdown).lower()
    for interdit in ["classement", "palmarès", "mauvais collège", "meilleur"]:
        assert interdit not in texte


def test_comparaisons_un_seul_departement_message(donnees_presentes):
    from observatoire.vues import Filtres

    at = AppTest.from_file(str(APP / "app.py"), default_timeout=60).run()
    at.switch_page("pages/comparaisons.py")
    at.session_state["filtres"] = Filtres(departements=["93"], secteurs=["public", "privé"], session=2025)
    at.run()
    assert not at.exception
    assert any("au moins deux départements" in i.value for i in at.info)


def test_comparaisons_lien_entre_sessions_loin_d_un_lien_parfait(academie_fictive):
    at = ouvrir("pages/comparaisons.py")
    assert not at.exception
    texte = " ".join(m.value for m in at.markdown)
    assert "loin d'un lien parfait" in texte and "changent de signe" in texte
    assert "raison de la règle retenue" in texte


def test_donnees_manquantes_s_affiche(donnees_presentes):
    at = ouvrir("pages/donnees_manquantes.py")
    assert not at.exception
    assert at.title[0].value.startswith("Données manquantes")
    assert _sources(at) == 2
    texte = " ".join(m.value for m in at.markdown)
    assert "ni proposés, ni écartés" in texte
    assert "probable" in texte  # les explications non vérifiées sont présentées comme telles
    for interdit in ["classement", "palmarès", "mauvais collège"]:
        assert interdit not in texte.lower()


def test_donnees_manquantes_aucun_departement(donnees_presentes):
    from observatoire.vues import Filtres

    at = AppTest.from_file(str(APP / "app.py"), default_timeout=60).run()
    at.switch_page("pages/donnees_manquantes.py")
    at.session_state["filtres"] = Filtres(departements=[], secteurs=["public"], session=2025)
    at.run()
    assert not at.exception
    assert any("Aucun département" in w.value for w in at.warning)


def test_methode_s_affiche_avec_credits_et_decisions(donnees_presentes):
    at = ouvrir("pages/methode.py")
    assert not at.exception
    assert at.title[0].value.startswith("Méthode et limites")
    assert _sources(at) == 2
    texte = " ".join(m.value for m in at.markdown)
    assert commun.CREDITS in texte  # ligne de crédits du binôme
    assert "Mouhamad Aicha" in texte and "Mohamed Rayen Aissa" in texte
    assert "corrélation" in texte.lower() and "Pas de cause" in texte
    assert len(at.dataframe) == 3  # sources, résultat/corrélation/hypothèse/causalité, décisions
    decisions = at.dataframe[2].value
    assert "D-009" in decisions["Code"].tolist()  # les codes internes sont ici, et seulement ici


def test_tous_les_ecrans_sont_dans_le_menu():
    assert [f for f, _ in commun.ecrans_disponibles()] == [f for f, _ in commun.ECRANS]


def test_langue_francaise_et_couleur_des_legendes(donnees_presentes):
    """D-018 : la page passe en « fr » et les légendes en #595959 (7,0:1).

    Le script s'exécute dans le navigateur : ici on vérifie qu'il est bien envoyé, et que app.py
    l'insère avant le menu, donc sur chaque écran. Le résultat réel a été vérifié dans Chrome.
    """
    at = lancer()
    blocs = [h.proto for h in at.get("html")]
    assert any(b.unsafe_allow_javascript and 'document.documentElement.lang = "fr"' in b.body for b in blocs)
    assert any('[data-testid="stCaptionContainer"]' in b.body and "#595959" in b.body for b in blocs)
    source_app = (APP / "app.py").read_text(encoding="utf-8")
    assert source_app.index("commun.appliquer_accessibilite()") < source_app.index("st.navigation(")
    assert commun.COULEUR_LEGENDES == "#595959"
