from unittest.mock import Mock

from django.test import TestCase, RequestFactory
from django.utils import timezone

from accounts.models import Utilisateur, Administrateur, Programme, Niveau, Etudiant
from core.models import Signalement
from core.admin import prendre_en_charge, marquer_traites


class ActionsModerationTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.utilisateur_admin = Utilisateur.objects.create_superuser(
            email="admin-moderation@test.com",
            password="Test12345!",
        )
        cls.admin = Administrateur.objects.create(
            nom="Admin", prenom="Campus", id_utilisateur=cls.utilisateur_admin
        )
        programme = Programme.objects.create(libelle_programme="Informatique")
        niveau = Niveau.objects.create(libelle_niveau="Licence 1")
        utilisateur = Utilisateur.objects.create_user(
            email="auteur-signalement@test.com",
            password="Test12345!",
            type_compte="ETUDIANT",
        )
        cls.etudiant = Etudiant.objects.create(
            nom="Auteur", prenom="Test", matricule="SIG-001",
            statut_compte="ACTIF", date_inscription=timezone.now(),
            id_programme=programme, id_niveau=niveau, id_utilisateur=utilisateur,
        )

    def setUp(self):
        self.factory = RequestFactory()
        self.request = self.factory.post("/admin/core/signalement/")
        self.request.user = self.utilisateur_admin
        self.modeladmin = Mock()
        self.signalement = Signalement.objects.create(
            motif="Comportement inapproprié",
            description="Signalement de test.",
            date_signalement=timezone.now(),
            id_etudiant_auteur=self.etudiant,
            id_etudiant_cible=self.etudiant,
        )

    def test_prendre_en_charge_associe_admin_et_statut(self):
        prendre_en_charge(self.modeladmin, self.request, Signalement.objects.filter(pk=self.signalement.pk))
        self.signalement.refresh_from_db()
        self.assertEqual(self.signalement.statut_traitement, "EN_COURS")
        self.assertEqual(self.signalement.id_admin, self.admin)
        self.assertIsNone(self.signalement.date_traitement)

    def test_marquer_traite_associe_admin_et_date(self):
        marquer_traites(self.modeladmin, self.request, Signalement.objects.filter(pk=self.signalement.pk))
        self.signalement.refresh_from_db()
        self.assertEqual(self.signalement.statut_traitement, "TRAITE")
        self.assertEqual(self.signalement.id_admin, self.admin)
        self.assertIsNotNone(self.signalement.date_traitement)
