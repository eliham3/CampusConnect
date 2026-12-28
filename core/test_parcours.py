"""Tests fonctionnels des notifications, favoris et du tableau de bord."""

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Etudiant, Niveau, Programme, Utilisateur
from core.models import FavoriEtudiant, FavoriProjet, Notification
from projects.models import Equipe, Projet


class ParcoursEtudiantCoreTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.programme = Programme.objects.create(
            libelle_programme="Informatique",
        )
        cls.niveau = Niveau.objects.create(
            libelle_niveau="Licence 3",
        )
        cls.etudiant = cls.creer_etudiant(
            email="etudiant.core@test.com",
            matricule="CORE-001",
            nom="Kouassi",
            prenom="Awa",
        )
        cls.autre_etudiant = cls.creer_etudiant(
            email="autre.core@test.com",
            matricule="CORE-002",
            nom="Yao",
            prenom="Jean",
        )
        equipe = Equipe.objects.create(date_creation=timezone.now())
        cls.projet = Projet.objects.create(
            titre="Projet de test",
            description="Description du projet de test.",
            categorie="Informatique",
            objectifs="Tester les parcours fonctionnels.",
            taille_equipe_max=4,
            modalite="HYBRIDE",
            date_publication=timezone.now(),
            id_etudiant=cls.autre_etudiant,
            id_equipe=equipe,
        )

    @classmethod
    def creer_etudiant(cls, email, matricule, nom, prenom):
        utilisateur = Utilisateur.objects.create_user(
            email=email,
            password="Test12345!",
            type_compte="ETUDIANT",
        )
        return Etudiant.objects.create(
            nom=nom,
            prenom=prenom,
            matricule=matricule,
            statut_compte="ACTIF",
            date_inscription=timezone.now(),
            id_programme=cls.programme,
            id_niveau=cls.niveau,
            id_utilisateur=utilisateur,
        )

    def connecter_etudiant(self):
        self.client.force_login(self.etudiant.id_utilisateur)

    # Notifications
    def test_un_etudiant_ne_voit_que_ses_notifications(self):
        notification_privee = Notification.objects.create(
            type_notification="PROJET",
            contenu="Votre candidature a été acceptée.",
            date_creation=timezone.now(),
            id_etudiant=self.etudiant,
        )
        Notification.objects.create(
            type_notification="MESSAGE",
            contenu="Notification d'un autre étudiant.",
            date_creation=timezone.now(),
            id_etudiant=self.autre_etudiant,
        )
        self.connecter_etudiant()

        response = self.client.get(reverse("mes_notifications"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, notification_privee.contenu)
        self.assertNotContains(response, "Notification d'un autre étudiant.")

    def test_marquer_notification_comme_lue_par_post(self):
        notification = Notification.objects.create(
            type_notification="PROJET",
            contenu="Décision concernant votre candidature.",
            date_creation=timezone.now(),
            id_etudiant=self.etudiant,
        )
        self.connecter_etudiant()

        response = self.client.post(
            reverse(
                "marquer_notification_lue",
                args=[notification.id_notification],
            )
        )

        notification.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertIsNotNone(notification.date_lecture)

    def test_un_etudiant_ne_peut_pas_marquer_la_notification_d_un_autre(self):
        notification = Notification.objects.create(
            type_notification="MESSAGE",
            contenu="Notification privée.",
            date_creation=timezone.now(),
            id_etudiant=self.autre_etudiant,
        )
        self.connecter_etudiant()

        response = self.client.post(
            reverse(
                "marquer_notification_lue",
                args=[notification.id_notification],
            )
        )

        notification.refresh_from_db()
        self.assertEqual(response.status_code, 404)
        self.assertIsNone(notification.date_lecture)

    def test_une_requete_get_ne_marque_pas_une_notification_comme_lue(self):
        notification = Notification.objects.create(
            type_notification="MESSAGE",
            contenu="Notification non lue.",
            date_creation=timezone.now(),
            id_etudiant=self.etudiant,
        )
        self.connecter_etudiant()

        response = self.client.get(
            reverse(
                "marquer_notification_lue",
                args=[notification.id_notification],
            )
        )

        notification.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(notification.date_lecture)

    # Favoris étudiants
    def test_ajouter_etudiant_aux_favoris_et_eviter_les_doublons(self):
        self.connecter_etudiant()
        url = reverse(
            "ajouter_favori_etudiant",
            args=[self.autre_etudiant.id_etudiant],
        )

        premiere_reponse = self.client.post(url)
        seconde_reponse = self.client.post(url)

        self.assertEqual(premiere_reponse.status_code, 302)
        self.assertEqual(seconde_reponse.status_code, 302)
        self.assertEqual(
            FavoriEtudiant.objects.filter(
                id_etudiant_auteur=self.etudiant,
                id_etudiant_cible=self.autre_etudiant,
            ).count(),
            1,
        )

    def test_un_etudiant_ne_peut_pas_s_ajouter_a_ses_favoris(self):
        self.connecter_etudiant()

        response = self.client.post(
            reverse(
                "ajouter_favori_etudiant",
                args=[self.etudiant.id_etudiant],
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            FavoriEtudiant.objects.filter(
                id_etudiant_auteur=self.etudiant,
                id_etudiant_cible=self.etudiant,
            ).exists()
        )

    # Favoris projets
    def test_ajouter_projet_aux_favoris_et_eviter_les_doublons(self):
        self.connecter_etudiant()
        url = reverse(
            "ajouter_favori_projet",
            args=[self.projet.id_projet],
        )

        premiere_reponse = self.client.post(url)
        seconde_reponse = self.client.post(url)

        self.assertEqual(premiere_reponse.status_code, 302)
        self.assertEqual(seconde_reponse.status_code, 302)
        self.assertEqual(
            FavoriProjet.objects.filter(
                id_etudiant=self.etudiant,
                id_projet=self.projet,
            ).count(),
            1,
        )

    def test_un_etudiant_ne_peut_pas_supprimer_le_favori_d_un_autre(self):
        favori = FavoriProjet.objects.create(
            date_ajout=timezone.now(),
            id_etudiant=self.autre_etudiant,
            id_projet=self.projet,
        )
        self.connecter_etudiant()

        response = self.client.post(
            reverse(
                "retirer_favori_projet",
                args=[favori.id_favori_projet],
            )
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(FavoriProjet.objects.filter(pk=favori.pk).exists())

    def test_tableau_de_bord_est_accessible_a_un_etudiant_connecte(self):
        self.connecter_etudiant()

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["etudiant"], self.etudiant)
        self.assertIn("recommandations", response.context)
        self.assertIn("recommandations_projets", response.context)
