from django.test import TestCase
from django.utils import timezone

from accounts.models import Utilisateur, Programme, Niveau, Etudiant
from core.models import Notification
from mentoring.views import notifier_etudiant


class NotificationsAccompagnementTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        utilisateur = Utilisateur.objects.create_user(
            email="notification@test.com",
            password="Test12345!",
            type_compte="ETUDIANT",
        )
        programme = Programme.objects.create(libelle_programme="Informatique")
        niveau = Niveau.objects.create(libelle_niveau="Licence 2")
        cls.etudiant = Etudiant.objects.create(
            nom="Test",
            prenom="Etudiant",
            matricule="NOTIF-001",
            statut_compte="ACTIF",
            date_inscription=timezone.now(),
            id_programme=programme,
            id_niveau=niveau,
            id_utilisateur=utilisateur,
        )

    def test_creer_notification_pour_un_etudiant(self):
        notifier_etudiant(
            self.etudiant,
            "DEMANDE_ACCOMPAGNEMENT",
            "Une nouvelle demande est disponible.",
        )
        notification = Notification.objects.get(id_etudiant=self.etudiant)
        self.assertEqual(notification.type_notification, "DEMANDE_ACCOMPAGNEMENT")
        self.assertEqual(notification.contenu, "Une nouvelle demande est disponible.")
        self.assertIsNotNone(notification.date_creation)

    def test_ne_pas_creer_notification_sans_etudiant(self):
        notifier_etudiant(None, "DEMANDE_ACCOMPAGNEMENT", "Test")
        self.assertEqual(Notification.objects.count(), 0)
