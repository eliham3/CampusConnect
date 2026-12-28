from django.test import TestCase
from django.utils import timezone

from accounts.models import (
    Utilisateur, Programme, Niveau, Etudiant,
    DemandeInscription, DemandeModificationMatricule,
)
from accounts.services_suppression import anonymiser_etudiant


class AnonymisationCompteTest(TestCase):
    def setUp(self):
        self.utilisateur = Utilisateur.objects.create_user(
            email="suppression-test@campusconnect.invalid",
            password="TestPassword123!",
            type_compte="ETUDIANT",
        )
        programme = Programme.objects.create(libelle_programme="Informatique")
        niveau = Niveau.objects.create(libelle_niveau="L3")
        self.etudiant = Etudiant.objects.create(
            nom="Test", prenom="Etudiant", matricule="SUPPR001",
            statut_compte="ACTIF", date_inscription=timezone.now(),
            id_programme=programme, id_niveau=niveau,
            id_utilisateur=self.utilisateur,
        )

    def test_anonymise_compte_et_supprime_references_aux_photos(self):
        demande_inscription = DemandeInscription.objects.create(
            photo_carte_etudiant="verification/carte-test.jpg",
            date_demande=timezone.now(),
            statut_demande="REFUSEE",
            id_etudiant=self.etudiant,
        )
        demande_matricule = DemandeModificationMatricule.objects.create(
            nouveau_matricule="SUPPR002",
            photo_nouvelle_carte="verification/nouvelle-carte.jpg",
            id_etudiant=self.etudiant,
            statut_demande="REFUSEE",
        )

        anonymiser_etudiant(self.etudiant.pk)

        self.etudiant.refresh_from_db()
        self.utilisateur.refresh_from_db()
        demande_inscription.refresh_from_db()
        demande_matricule.refresh_from_db()

        self.assertEqual(self.etudiant.nom, "Ancien membre")
        self.assertEqual(self.etudiant.prenom, "Ancien membre")
        self.assertTrue(self.utilisateur.desactive_par_etudiant)
        self.assertFalse(self.utilisateur.is_active)
        self.assertFalse(self.utilisateur.has_usable_password())
        self.assertEqual(demande_inscription.photo_carte_etudiant, "")
        self.assertIsNone(demande_inscription.id_etudiant_id)
        self.assertIsNone(demande_inscription.etudiant_en_attente_id)
        self.assertEqual(demande_matricule.photo_nouvelle_carte, "")
        self.assertIsNone(demande_matricule.id_etudiant_id)
        self.assertIsNone(demande_matricule.etudiant_avec_demande_en_attente_id)

    def test_anonymisation_idempotente(self):
        anonymiser_etudiant(self.etudiant.pk)
        self.utilisateur.refresh_from_db()
        email_anonyme = self.utilisateur.email
        anonymiser_etudiant(self.etudiant.pk)
        self.utilisateur.refresh_from_db()
        self.assertEqual(self.utilisateur.email, email_anonyme)
    def test_demande_modification_matricule_en_attente_est_cloturee(self):
        demande = DemandeModificationMatricule.objects.create(
            nouveau_matricule="SUPPR003",
            photo_nouvelle_carte="verification/carte-en-attente.jpg",
            id_etudiant=self.etudiant,
            statut_demande="EN_ATTENTE",
        )

        anonymiser_etudiant(self.etudiant.pk)
        demande.refresh_from_db()

        self.assertEqual(demande.statut_demande, "REFUSEE")
        self.assertEqual(demande.photo_nouvelle_carte, "")
        self.assertIsNone(demande.id_etudiant_id)
        self.assertIsNone(demande.etudiant_avec_demande_en_attente_id)
        self.assertIsNone(demande.matricule_en_attente)

