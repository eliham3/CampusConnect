
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from accounts.models import (
    Utilisateur,
    Programme,
    Niveau,
    Etudiant,
)

from mentoring.models import (
    ProfilAccompagnement,
    DemandeAccompagnement,
    Accompagnement,
)


class MentoringModelsTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.utilisateur = Utilisateur.objects.create_user(
            email="etudiant@test.com",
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

    def creer_profil(self, **kwargs):
        donnees = {
            "type_accompagnement": "TUTORAT",
            "capacite_max": 5,
            "id_etudiant": self.etudiant,
        }
        donnees.update(kwargs)

        return ProfilAccompagnement.objects.create(**donnees)

    def creer_demande(self, profil, **kwargs):
        maintenant = timezone.now()

        donnees = {
            "objectifs": "Améliorer mes compétences en programmation.",
            "date_demande": maintenant,
            "date_expiration": maintenant + timedelta(days=30),
            "id_etudiant": self.etudiant,
            "id_profil_accompagnement": profil,
        }
        donnees.update(kwargs)

        return DemandeAccompagnement.objects.create(**donnees)

    def test_creation_profil_accompagnement(self):
        profil = self.creer_profil()

        self.assertEqual(profil.capacite_max, 5)
        self.assertEqual(profil.statut_profil, "ACTIF")

    def test_capacite_profil_superieure_ou_egale_a_un(self):
        profil = ProfilAccompagnement(
            type_accompagnement="TUTORAT",
            capacite_max=0,
            id_etudiant=self.etudiant,
        )

        with self.assertRaises(ValidationError):
            profil.full_clean()

    def test_suppression_etudiant_conserve_profil(self):
        profil = self.creer_profil()

        self.etudiant.delete()

        profil.refresh_from_db()

        self.assertIsNone(profil.id_etudiant)
        self.assertTrue(
            ProfilAccompagnement.objects.filter(
                pk=profil.pk
            ).exists()
        )

    def test_creation_demande_accompagnement(self):
        profil = self.creer_profil()
        demande = self.creer_demande(profil)

        self.assertEqual(
            demande.statut_demande,
            "EN_ATTENTE",
        )
        self.assertFalse(demande.renouvellement_effectue)

    def test_date_expiration_apres_date_demande(self):
        maintenant = timezone.now()
        profil = self.creer_profil()

        demande = DemandeAccompagnement(
            objectifs="Apprendre Python",
            date_demande=maintenant,
            date_expiration=maintenant - timedelta(days=1),
            id_etudiant=self.etudiant,
            id_profil_accompagnement=profil,
        )

        with self.assertRaises(ValidationError):
            demande.full_clean()

    def test_creation_accompagnement(self):
        profil = self.creer_profil()
        demande = self.creer_demande(profil)

        accompagnement = Accompagnement.objects.create(
            date_creation=timezone.now(),
            modalite="PRESENTIEL",
            id_demande_accompagnement=demande,
        )

        self.assertEqual(
            accompagnement.statut_accompagnement,
            "EN_COURS",
        )

    def test_date_fin_ne_peut_pas_preceder_date_debut(self):
        profil = self.creer_profil()
        demande = self.creer_demande(profil)

        accompagnement = Accompagnement(
            date_creation=timezone.now(),
            date_debut=timezone.now().date(),
            date_fin=timezone.now().date() - timedelta(days=1),
            modalite="PRESENTIEL",
            id_demande_accompagnement=demande,
        )

        with self.assertRaises(ValidationError):
            accompagnement.full_clean()
