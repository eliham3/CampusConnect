from django.test import TestCase

# Create your tests here.
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.models import (
    Utilisateur,
    Programme,
    Niveau,
    Etudiant,
)
from messaging.models import Conversation, ParticipationConversation


class ParticipationConversationTest(TestCase):

    def setUp(self):
        utilisateur = Utilisateur.objects.create_user(
            email="participant@test.com",
            password="test123",
            type_compte="ETUDIANT",
        )

        programme = Programme.objects.create(
            libelle_programme="Informatique"
        )

        niveau = Niveau.objects.create(
            libelle_niveau="L3"
        )

        self.etudiant = Etudiant.objects.create(
            nom="Test",
            prenom="Participant",
            matricule="TEST002",
            statut_compte="ACTIF",
            date_inscription=timezone.now(),
            id_programme=programme,
            id_niveau=niveau,
            id_utilisateur=utilisateur,
        )

        self.conversation = Conversation.objects.create(
            type_conversation="PRIVEE",
            date_creation=timezone.now(),
        )

    def test_empecher_deux_participations_actives(self):

        ParticipationConversation.objects.create(
            date_adhesion=timezone.now(),
            statut_participation="ACTIF",
            id_etudiant=self.etudiant,
            id_conversation=self.conversation,
        )

        with self.assertRaises(ValidationError):
            ParticipationConversation.objects.create(
                date_adhesion=timezone.now(),
                statut_participation="ACTIF",
                id_etudiant=self.etudiant,
                id_conversation=self.conversation,
            )