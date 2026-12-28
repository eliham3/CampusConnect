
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

    def test_un_etudiant_peut_avoir_tutorat_et_mentorat(self):
        tutorat = self.creer_profil(type_accompagnement="TUTORAT")
        mentorat = self.creer_profil(type_accompagnement="MENTORAT")
        self.assertNotEqual(tutorat.pk, mentorat.pk)
        self.assertEqual(
            ProfilAccompagnement.objects.filter(id_etudiant=self.etudiant).count(), 2
        )

    def test_un_etudiant_ne_peut_pas_avoir_deux_profils_du_meme_type(self):
        from django.db import IntegrityError, transaction
        self.creer_profil(type_accompagnement="TUTORAT")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.creer_profil(type_accompagnement="TUTORAT")


class ReglesNiveauxAccompagnementTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        from mentoring.views import rang_niveau, niveau_accompagnateur_superieur
        cls.programme = Programme.objects.create(libelle_programme="Informatique")
        cls.etudiants = {}
        for code, libelle in [("L1", "Licence 1"), ("L2", "Licence 2"), ("L3", "Licence 3"), ("M1", "Master 1"), ("M2", "Master 2")]:
            niveau = Niveau.objects.create(libelle_niveau=libelle)
            utilisateur = Utilisateur.objects.create_user(
                email=f"{code.lower()}@test.com", password="Test12345!", type_compte="ETUDIANT"
            )
            cls.etudiants[code] = Etudiant.objects.create(
                nom="Test", prenom=code, matricule=f"UNA-{code}", statut_compte="ACTIF",
                date_inscription=timezone.now(), id_programme=cls.programme,
                id_niveau=niveau, id_utilisateur=utilisateur,
            )

    def test_l1_peut_demander_a_l2_l3_m1_m2(self):
        from mentoring.views import niveau_accompagnateur_superieur
        demandeur = self.etudiants["L1"]
        for code in ("L2", "L3", "M1", "M2"):
            self.assertTrue(niveau_accompagnateur_superieur(demandeur, self.etudiants[code]))

    def test_l2_peut_demander_a_l3_m1_m2(self):
        from mentoring.views import niveau_accompagnateur_superieur
        demandeur = self.etudiants["L2"]
        for code in ("L3", "M1", "M2"):
            self.assertTrue(niveau_accompagnateur_superieur(demandeur, self.etudiants[code]))

    def test_l3_peut_demander_a_m1_m2(self):
        from mentoring.views import niveau_accompagnateur_superieur
        demandeur = self.etudiants["L3"]
        for code in ("M1", "M2"):
            self.assertTrue(niveau_accompagnateur_superieur(demandeur, self.etudiants[code]))

    def test_demande_vers_niveau_egal_ou_inferieur_refusee(self):
        from mentoring.views import niveau_accompagnateur_superieur
        self.assertFalse(niveau_accompagnateur_superieur(self.etudiants["L2"], self.etudiants["L2"]))
        self.assertFalse(niveau_accompagnateur_superieur(self.etudiants["L3"], self.etudiants["L2"]))
        self.assertFalse(niveau_accompagnateur_superieur(self.etudiants["M1"], self.etudiants["L3"]))

    def test_libelles_courts_sont_reconnus(self):
        from mentoring.views import rang_niveau
        niveau = Niveau.objects.create(libelle_niveau="L3")
        utilisateur = Utilisateur.objects.create_user(email="alias@test.com", password="Test12345!", type_compte="ETUDIANT")
        etudiant = Etudiant.objects.create(
            nom="Test", prenom="Alias", matricule="UNA-ALIAS", statut_compte="ACTIF",
            date_inscription=timezone.now(), id_programme=self.programme,
            id_niveau=niveau, id_utilisateur=utilisateur,
        )
        self.assertEqual(rang_niveau(etudiant), 3)
