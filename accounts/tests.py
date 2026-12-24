from django.test import TestCase

from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.models import (
    Utilisateur,
    Programme,
    Niveau,
    Etudiant,
    DemandeInscription,
)


class DemandeInscriptionTest(TestCase):

    def setUp(self):
        self.utilisateur = Utilisateur.objects.create_user(
            email="test@campusconnect.com",
            password="test123",
            type_compte="ETUDIANT",
        )

        self.programme = Programme.objects.create(
            libelle_programme="Informatique"
        )

        self.niveau = Niveau.objects.create(
            libelle_niveau="L3"
        )

        self.etudiant = Etudiant.objects.create(
            nom="Test",
            prenom="Etudiant",
            matricule="TEST001",
            statut_compte="ACTIF",
            date_inscription=timezone.now(),
            id_programme=self.programme,
            id_niveau=self.niveau,
            id_utilisateur=self.utilisateur,
        )

    def test_empecher_deux_demandes_en_attente(self):

        DemandeInscription.objects.create(
            photo_carte_etudiant="carte1.jpg",
            date_demande=timezone.now(),
            statut_demande="EN_ATTENTE",
            id_etudiant=self.etudiant,
            cgu_acceptee=True,
            politique_confidentialite_acceptee=True,
            informations_exactes_confirmees=True,
            date_consentement=timezone.now(),
        )

        with self.assertRaises(ValidationError):
            DemandeInscription.objects.create(
                photo_carte_etudiant="carte2.jpg",
                date_demande=timezone.now(),
                statut_demande="EN_ATTENTE",
                id_etudiant=self.etudiant,
                cgu_acceptee=True,
                politique_confidentialite_acceptee=True,
                informations_exactes_confirmees=True,
                date_consentement=timezone.now(),
            )

    def test_enregistrer_les_consentements(self):
        demande = DemandeInscription.objects.create(
            photo_carte_etudiant="carte_test.jpg",
            date_demande=timezone.now(),
            statut_demande="EN_ATTENTE",
            id_etudiant=self.etudiant,
            cgu_acceptee=True,
            politique_confidentialite_acceptee=True,
            informations_exactes_confirmees=True,
            date_consentement=timezone.now(),
        )

        demande.refresh_from_db()

        self.assertTrue(demande.cgu_acceptee)
        self.assertTrue(demande.politique_confidentialite_acceptee)
        self.assertTrue(demande.informations_exactes_confirmees)
        self.assertIsNotNone(demande.date_consentement)

    def test_refuser_demande_sans_consentement(self):
        with self.assertRaises(ValidationError):
            DemandeInscription.objects.create(
                photo_carte_etudiant="carte_test.jpg",
                date_demande=timezone.now(),
                statut_demande="EN_ATTENTE",
                id_etudiant=self.etudiant,
            )   

    def test_page_changement_mot_de_passe_accessible_apres_connexion(self):
        self.client.force_login(self.utilisateur)

        response = self.client.get(
            "/accounts/changer-mot-de-passe/"
        )

        self.assertEqual(response.status_code, 200)


    def test_changer_mot_de_passe(self):
        self.client.force_login(self.utilisateur)

        response = self.client.post(
            "/accounts/changer-mot-de-passe/",
            {
                "old_password": "test123",
                "new_password1": "NouveauMotDePasse123!",
                "new_password2": "NouveauMotDePasse123!",
            },
        )

        self.utilisateur.refresh_from_db()

        self.assertTrue(
            self.utilisateur.check_password("NouveauMotDePasse123!")
        )