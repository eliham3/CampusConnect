
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from matching.models import CategorieCompetence, PropositionCompetence


class CategorieCompetenceTests(TestCase):

    def test_creation_categorie(self):
        categorie = CategorieCompetence.objects.create(
            libelle_categorie="Programmation",
            description="Compétences en développement logiciel.",
        )

        self.assertEqual(categorie.libelle_categorie, "Programmation")
        self.assertEqual(str(categorie), "Programmation")

    def test_refus_categorie_en_doublon(self):
        CategorieCompetence.objects.create(
            libelle_categorie="Programmation"
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CategorieCompetence.objects.create(
                    libelle_categorie="Programmation"
                )


class PropositionCompetenceTests(TestCase):

    def test_creation_proposition(self):
        proposition = PropositionCompetence.objects.create(
            libelle_propose="Développement mobile",
            date_proposition=timezone.now(),
        )

        self.assertEqual(
            proposition.statut_proposition,
            "EN_ATTENTE",
        )
        self.assertEqual(
            str(proposition),
            "Développement mobile",
        )

    def test_libelle_vide_refuse(self):
        proposition = PropositionCompetence(
            libelle_propose="   ",
            date_proposition=timezone.now(),
        )

        with self.assertRaises(ValidationError):
            proposition.full_clean()

    def test_libelle_est_nettoye(self):
        proposition = PropositionCompetence(
            libelle_propose="  Python  ",
            date_proposition=timezone.now(),
        )

        proposition.full_clean()

        self.assertEqual(proposition.libelle_propose, "Python")
