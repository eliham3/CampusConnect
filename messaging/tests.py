
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.models import (
    Utilisateur,
    Programme,
    Niveau,
    Etudiant,
)

from messaging.models import (
    Conversation,
    ParticipationConversation,
    Message,
)


class MessagerieTestBase(TestCase):

    def setUp(self):
        self.programme = Programme.objects.create(
            libelle_programme="Informatique"
        )

        self.niveau = Niveau.objects.create(
            libelle_niveau="L3"
        )

        self.etudiant = self.creer_etudiant(
            "participant@test.com",
            "TEST002",
        )

        self.conversation = Conversation.objects.create(
            type_conversation="PRIVEE",
            date_creation=timezone.now(),
        )

    def creer_etudiant(self, email, matricule):
        utilisateur = Utilisateur.objects.create_user(
            email=email,
            password="test123",
            type_compte="ETUDIANT",
        )

        return Etudiant.objects.create(
            nom="Test",
            prenom="Participant",
            matricule=matricule,
            statut_compte="ACTIF",
            date_inscription=timezone.now(),
            id_programme=self.programme,
            id_niveau=self.niveau,
            id_utilisateur=utilisateur,
        )


class ParticipationConversationTest(MessagerieTestBase):

    def test_creer_participation_active(self):
        participation = ParticipationConversation.objects.create(
            date_adhesion=timezone.now(),
            statut_participation="ACTIF",
            id_etudiant=self.etudiant,
            id_conversation=self.conversation,
        )

        self.assertEqual(
            participation.statut_participation,
            "ACTIF",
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

    def test_autoriser_une_nouvelle_participation_apres_depart(self):
        maintenant = timezone.now()

        ParticipationConversation.objects.create(
            date_adhesion=maintenant,
            date_depart=maintenant,
            statut_participation="INACTIF",
            id_etudiant=self.etudiant,
            id_conversation=self.conversation,
        )

        nouvelle_participation = ParticipationConversation.objects.create(
            date_adhesion=maintenant,
            statut_participation="ACTIF",
            id_etudiant=self.etudiant,
            id_conversation=self.conversation,
        )

        self.assertEqual(
            nouvelle_participation.statut_participation,
            "ACTIF",
        )

    def test_refuser_date_depart_avant_date_adhesion(self):
        maintenant = timezone.now()

        participation = ParticipationConversation(
            date_adhesion=maintenant,
            date_depart=maintenant - timezone.timedelta(days=1),
            statut_participation="INACTIF",
            id_etudiant=self.etudiant,
            id_conversation=self.conversation,
        )

        with self.assertRaises(ValidationError):
            participation.full_clean()

    def test_refuser_participation_active_avec_date_depart(self):
        participation = ParticipationConversation(
            date_adhesion=timezone.now(),
            date_depart=timezone.now(),
            statut_participation="ACTIF",
            id_etudiant=self.etudiant,
            id_conversation=self.conversation,
        )

        with self.assertRaises(ValidationError):
            participation.full_clean()


class MessageTest(MessagerieTestBase):

    def test_creer_message_valide(self):
        ParticipationConversation.objects.create(
            id_etudiant=self.etudiant,
            id_conversation=self.conversation,
            date_adhesion=timezone.now(),
            statut_participation="ACTIF",
        )

        message = Message(
            contenu="Bonjour, comment vas-tu ?",
            id_conversation=self.conversation,
            id_etudiant=self.etudiant,
            date_envoi=timezone.now(),
            statut_message="ENVOYE",
        )

        message.full_clean()

        self.assertEqual(message.contenu, "Bonjour, comment vas-tu ?")

    def test_refuser_message_vide(self):
        message = Message(
            contenu="   ",
            date_envoi=timezone.now(),
            statut_message="ENVOYE",
            id_conversation=self.conversation,
            id_etudiant=self.etudiant,
        )

        with self.assertRaises(ValidationError):
            message.full_clean()
