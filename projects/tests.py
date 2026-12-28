
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from accounts.models import Utilisateur, Programme, Niveau, Etudiant
from projects.models import (
    Equipe,
    Projet,
    Candidature,
    TransfertResponsabilite,
)


class ProjectsModelsTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.utilisateur = Utilisateur.objects.create_user(
            email="projet@test.com",
            password="Test12345!",
            type_compte="ETUDIANT",
        )

        cls.programme = Programme.objects.create(
            libelle_programme="Informatique",
        )

        cls.niveau = Niveau.objects.create(
            libelle_niveau="Licence 3",
        )

        cls.etudiant = Etudiant.objects.create(
            nom="Kouassi",
            prenom="Jean",
            matricule="UNA2026001",
            statut_compte="ACTIF",
            date_inscription=timezone.now(),
            id_programme=cls.programme,
            id_niveau=cls.niveau,
            id_utilisateur=cls.utilisateur,
        )

        cls.equipe = Equipe.objects.create(
            date_creation=timezone.now(),
        )

        cls.projet = Projet.objects.create(
            titre="Application CampusConnect",
            description="Application collaborative universitaire.",
            categorie="Informatique",
            objectifs="Faciliter la collaboration entre étudiants.",
            taille_equipe_max=5,
            modalite="HYBRIDE",
            date_publication=timezone.now(),
            id_etudiant=cls.etudiant,
            id_equipe=cls.equipe,
        )

    def test_statut_equipe_par_defaut(self):
        self.assertEqual(self.equipe.statut_equipe, "ACTIVE")

    def test_statut_projet_par_defaut(self):
        self.assertEqual(self.projet.statut, "RECRUTEMENT")

    def test_taille_equipe_positive(self):
        projet = Projet(
            titre="Projet test",
            description="Description",
            categorie="Informatique",
            objectifs="Objectif",
            taille_equipe_max=0,
            modalite="PRESENTIEL",
            date_publication=timezone.now(),
            id_equipe=self.equipe,
        )

        with self.assertRaises(ValidationError):
            projet.full_clean()

    def test_statut_candidature_par_defaut(self):
        candidature = Candidature.objects.create(
            date_candidature=timezone.now(),
            motivation="Je souhaite participer au projet.",
            id_projet=self.projet,
            id_etudiant=self.etudiant,
        )

        self.assertEqual(
            candidature.statut_candidature,
            "EN_ATTENTE",
        )

    def test_candidature_en_attente_sans_date_decision(self):
        candidature = Candidature(
            date_candidature=timezone.now(),
            date_decision=timezone.now(),
            motivation="Motivation",
            id_projet=self.projet,
            id_etudiant=self.etudiant,
        )

        with self.assertRaises(ValidationError):
            candidature.full_clean()

    def test_candidature_acceptee_avec_date_decision(self):
        candidature = Candidature(
            date_candidature=timezone.now(),
            date_decision=timezone.now(),
            motivation="Motivation",
            statut_candidature="ACCEPTEE",
            id_projet=self.projet,
            id_etudiant=self.etudiant,
        )

        candidature.full_clean()

    def test_transfert_vers_soi_meme_refuse(self):
        transfert = TransfertResponsabilite(
            id_equipe=self.equipe,
            responsable_actuel=self.etudiant,
            successeur=self.etudiant,
            date_demande=timezone.now(),
        )

        with self.assertRaises(ValidationError):
            transfert.full_clean()

    def test_statut_transfert_par_defaut(self):
        transfert = TransfertResponsabilite.objects.create(
            id_equipe=self.equipe,
            responsable_actuel=self.etudiant,
            date_demande=timezone.now(),
        )

        self.assertEqual(transfert.statut, "EN_ATTENTE")