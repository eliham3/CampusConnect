
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.models import (
    Utilisateur,
    Programme,
    Niveau,
    Etudiant,
    DemandeInscription,
    DemandeModificationMatricule,
    DemandeSuppressionCompte,
)


class AccountsTestBase(TestCase):

    def setUp(self):
        self.utilisateur = Utilisateur.objects.create_user(
            email="test@campusconnect.com",
            password="TestPassword123!",
            type_compte="ETUDIANT",
        )

        self.programme = Programme.objects.create(
            libelle_programme="Informatique"
        )

        self.niveau = Niveau.objects.create(
            libelle_niveau="L3"
        )

        self.etudiant = self.creer_etudiant(
            "TEST001",
            "test@campusconnect.com",
            self.utilisateur,
        )

    def creer_etudiant(self, matricule, email, utilisateur=None):
        if utilisateur is None:
            utilisateur = Utilisateur.objects.create_user(
                email=email,
                password="TestPassword123!",
                type_compte="ETUDIANT",
            )

        return Etudiant.objects.create(
            nom="Test",
            prenom="Etudiant",
            matricule=matricule,
            statut_compte="ACTIF",
            date_inscription=timezone.now(),
            id_programme=self.programme,
            id_niveau=self.niveau,
            id_utilisateur=utilisateur,
        )


class DemandeInscriptionTest(AccountsTestBase):

    def creer_demande(self, **kwargs):
        donnees = {
            "photo_carte_etudiant": "carte_test.jpg",
            "date_demande": timezone.now(),
            "statut_demande": "EN_ATTENTE",
            "id_etudiant": self.etudiant,
            "cgu_acceptee": True,
            "politique_confidentialite_acceptee": True,
            "informations_exactes_confirmees": True,
            "date_consentement": timezone.now(),
        }
        donnees.update(kwargs)

        return DemandeInscription.objects.create(**donnees)

    def test_empecher_deux_demandes_en_attente(self):
        self.creer_demande()

        with self.assertRaises(ValidationError):
            self.creer_demande()

    def test_enregistrer_les_consentements(self):
        demande = self.creer_demande()
        demande.refresh_from_db()

        self.assertTrue(demande.cgu_acceptee)
        self.assertTrue(demande.politique_confidentialite_acceptee)
        self.assertTrue(demande.informations_exactes_confirmees)
        self.assertIsNotNone(demande.date_consentement)

    def test_refuser_demande_sans_consentement(self):
        with self.assertRaises(ValidationError):
            self.creer_demande(
                cgu_acceptee=False,
                politique_confidentialite_acceptee=False,
                informations_exactes_confirmees=False,
                date_consentement=None,
            )


class DemandeModificationMatriculeTest(AccountsTestBase):

    def creer_demande(self, matricule, etudiant=None):
        return DemandeModificationMatricule.objects.create(
            nouveau_matricule=matricule,
            id_etudiant=etudiant or self.etudiant,
        )

    def test_empecher_deux_demandes_en_attente_pour_un_etudiant(self):
        self.creer_demande("NOUVEAU001")

        with self.assertRaises(ValidationError):
            self.creer_demande("NOUVEAU002")

    def test_refuser_un_matricule_deja_utilise(self):
        with self.assertRaises(ValidationError):
            self.creer_demande("TEST001")

    def test_empecher_deux_demandes_pour_le_meme_nouveau_matricule(self):
        autre_etudiant = self.creer_etudiant(
            "TEST002",
            "autre@campusconnect.com",
        )

        self.creer_demande("NOUVEAU001")

        with self.assertRaises(ValidationError):
            self.creer_demande("NOUVEAU001", autre_etudiant)


class DemandeSuppressionCompteTest(AccountsTestBase):

    def test_creer_demande_suppression(self):
        demande = DemandeSuppressionCompte.objects.create(
            id_etudiant=self.etudiant,
        )

        self.assertEqual(demande.statut, "EN_ATTENTE")
        self.assertIsNotNone(demande.date_suppression_prevue)

    def test_empecher_deux_demandes_suppression_en_attente(self):
        DemandeSuppressionCompte.objects.create(
            id_etudiant=self.etudiant,
        )

        with self.assertRaises(ValidationError):
            DemandeSuppressionCompte.objects.create(
                id_etudiant=self.etudiant,
            )


class ChangementMotDePasseTest(AccountsTestBase):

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
                "old_password": "TestPassword123!",
                "new_password1": "NouveauMotDePasse123!",
                "new_password2": "NouveauMotDePasse123!",
            },
        )

        self.utilisateur.refresh_from_db()

        self.assertTrue(
            self.utilisateur.check_password("NouveauMotDePasse123!")
        )
