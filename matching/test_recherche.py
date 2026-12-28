from django.test import TestCase
from django.utils import timezone
from django.urls import reverse
import re

from accounts.models import (
    Utilisateur, Programme, Niveau, Etudiant, Competence, Maitriser, Rechercher,
)


class RechercheEtudiantsTests(TestCase):
    def setUp(self):
        self.programme = Programme.objects.create(libelle_programme="Informatique")
        self.autre_programme = Programme.objects.create(libelle_programme="Mathématiques")
        self.niveau_l2 = Niveau.objects.create(libelle_niveau="L2")
        self.niveau_l3 = Niveau.objects.create(libelle_niveau="L3")
        self.python = Competence.objects.create(libelle="Python")
        self.sql = Competence.objects.create(libelle="SQL")
        self.java = Competence.objects.create(libelle="Java")

        self.viewer = self.creer_etudiant("SRCH001", "Alice", "Viewer")
        self.cible = self.creer_etudiant("SRCH002", "Brice", "Kouassi")
        self.autre = self.creer_etudiant(
            "SRCH003", "Clarisse", "Yao",
            programme=self.autre_programme, niveau=self.niveau_l2,
        )
        self.client.force_login(self.viewer.id_utilisateur)

    def creer_etudiant(self, matricule, prenom, nom, programme=None, niveau=None):
        utilisateur = Utilisateur.objects.create_user(
            email=f"{matricule.lower()}@example.test",
            password="TestPassword123!",
            type_compte="ETUDIANT",
        )
        return Etudiant.objects.create(
            nom=nom,
            prenom=prenom,
            matricule=matricule,
            statut_compte="ACTIF",
            date_inscription=timezone.now(),
            id_programme=programme or self.programme,
            id_niveau=niveau or self.niveau_l3,
            id_utilisateur=utilisateur,
        )

    def rechercher(self, **params):
        return self.client.get(reverse("rechercher_etudiants"), params)

    def ids_resultats(self, response):
        return {etudiant.id_etudiant for etudiant in response.context["etudiants"]}

    def cartes_resultats(self, response):
        """Retourne uniquement le HTML des cartes, hors formulaire de filtres."""
        html = response.content.decode()
        return re.findall(
            r'<article class="project-card">(.*?)</article>', html, flags=re.DOTALL
        )

    def test_recherche_textuelle_trouve_une_competence_maitrisee(self):
        Maitriser.objects.create(
            id_etudiant=self.cible, id_competence=self.python,
            niveau_maitrise="AVANCE",
        )
        response = self.rechercher(q="Python")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.ids_resultats(response), {self.cible.id_etudiant})

    def test_filtre_competence_maitrisee(self):
        Maitriser.objects.create(
            id_etudiant=self.cible, id_competence=self.sql,
            niveau_maitrise="INTERMEDIAIRE",
        )
        response = self.rechercher(competence=self.sql.id_competence)
        self.assertEqual(self.ids_resultats(response), {self.cible.id_etudiant})

    def test_filtre_competence_recherchee_respecte_visibilite(self):
        Rechercher.objects.create(id_etudiant=self.cible, id_competence=self.java)
        Rechercher.objects.create(id_etudiant=self.autre, id_competence=self.java)
        self.autre.afficher_competences_recherchees = True
        self.autre.save(update_fields=["afficher_competences_recherchees"])

        response = self.rechercher(competence_recherchee=self.java.id_competence)
        self.assertEqual(self.ids_resultats(response), {self.autre.id_etudiant})

    def test_recherche_textuelle_ne_revele_pas_competence_recherchee_privee(self):
        Rechercher.objects.create(id_etudiant=self.cible, id_competence=self.java)
        response = self.rechercher(q="Java")
        self.assertNotIn(self.cible.id_etudiant, self.ids_resultats(response))

    def test_recherche_textuelle_peut_trouver_competence_recherchee_visible(self):
        Rechercher.objects.create(id_etudiant=self.cible, id_competence=self.java)
        self.cible.afficher_competences_recherchees = True
        self.cible.save(update_fields=["afficher_competences_recherchees"])
        response = self.rechercher(q="Java")
        self.assertEqual(self.ids_resultats(response), {self.cible.id_etudiant})

    def test_combinaison_programme_niveau_et_competence(self):
        Maitriser.objects.create(
            id_etudiant=self.cible, id_competence=self.python,
            niveau_maitrise="EXPERT",
        )
        Maitriser.objects.create(
            id_etudiant=self.autre, id_competence=self.python,
            niveau_maitrise="EXPERT",
        )
        response = self.rechercher(
            programme=self.programme.id_programme,
            niveau=self.niveau_l3.id_niveau,
            competence=self.python.id_competence,
        )
        self.assertEqual(self.ids_resultats(response), {self.cible.id_etudiant})

    def test_annuaire_affiche_competences_maitrisees(self):
        Maitriser.objects.create(
            id_etudiant=self.cible, id_competence=self.python,
            niveau_maitrise="AVANCE",
        )
        response = self.rechercher()
        self.assertTrue(any("Python" in carte for carte in self.cartes_resultats(response)))

    def test_annuaire_n_affiche_pas_competence_recherchee_privee(self):
        Rechercher.objects.create(id_etudiant=self.cible, id_competence=self.java)
        response = self.rechercher()
        cartes = self.cartes_resultats(response)
        carte_cible = next(carte for carte in cartes if "Brice Kouassi" in carte)
        self.assertNotIn("Java", carte_cible)
        self.assertNotIn("Compétences recherchées", carte_cible)
