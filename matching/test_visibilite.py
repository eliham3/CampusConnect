from django.test import TestCase
from django.utils import timezone
from django.urls import reverse

from accounts.models import Utilisateur, Programme, Niveau, Etudiant


class VisibiliteProfilsTests(TestCase):
    def setUp(self):
        self.programme = Programme.objects.create(libelle_programme="Informatique")
        self.niveau = Niveau.objects.create(libelle_niveau="L3")
        self.utilisateur_connecte = Utilisateur.objects.create_user(
            email="visibilite-viewer@example.test",
            password="TestPassword123!",
            type_compte="ETUDIANT",
        )
        self.etudiant_connecte = self.creer_etudiant(
            "VISI001", "Etudiant", "Viewer", self.utilisateur_connecte
        )
        self.utilisateur_cible = Utilisateur.objects.create_user(
            email="profil-prive@example.test",
            password="TestPassword123!",
            type_compte="ETUDIANT",
        )
        self.etudiant_cible = self.creer_etudiant(
            "VISI002", "Profil", "Cible", self.utilisateur_cible
        )
        self.client.force_login(self.utilisateur_connecte)

    def creer_etudiant(self, matricule, prenom, nom, utilisateur, statut="ACTIF"):
        return Etudiant.objects.create(
            nom=nom,
            prenom=prenom,
            matricule=matricule,
            statut_compte=statut,
            date_inscription=timezone.now(),
            id_programme=self.programme,
            id_niveau=self.niveau,
            id_utilisateur=utilisateur,
        )

    def test_etudiant_actif_peut_consulter_un_profil_actif(self):
        response = self.client.get(
            reverse("profil_etudiant", args=[self.etudiant_cible.id_etudiant])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Profil Cible")
        self.assertContains(response, "Informatique")
        self.assertContains(response, "L3")

    def test_adresse_email_du_profil_ne_fuit_pas_dans_la_page(self):
        response = self.client.get(
            reverse("profil_etudiant", args=[self.etudiant_cible.id_etudiant])
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "profil-prive@example.test")

    def test_options_facultatives_masquees_par_defaut(self):
        response = self.client.get(
            reverse("profil_etudiant", args=[self.etudiant_cible.id_etudiant])
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["afficher_photo"])
        self.assertFalse(response.context["afficher_interets"])
        self.assertFalse(response.context["afficher_disponibilites"])
        self.assertFalse(response.context["afficher_competences_recherchees"])

    def test_etudiant_suspendu_ne_peut_pas_consulter_un_profil(self):
        self.etudiant_connecte.statut_compte = "SUSPENDU"
        self.etudiant_connecte.save()

        response = self.client.get(
            reverse("profil_etudiant", args=[self.etudiant_cible.id_etudiant])
        )

        self.assertRedirects(response, reverse("connexion_etudiant"))

    def test_etudiant_suspendu_ne_peut_pas_utiliser_l_annuaire(self):
        self.etudiant_connecte.statut_compte = "SUSPENDU"
        self.etudiant_connecte.save()

        response = self.client.get(reverse("rechercher_etudiants"))

        self.assertRedirects(response, reverse("connexion_etudiant"))

    def test_annuaire_ne_retourne_que_les_etudiants_actifs(self):
        utilisateur_suspendu = Utilisateur.objects.create_user(
            email="suspendu@example.test",
            password="TestPassword123!",
            type_compte="ETUDIANT",
        )
        self.creer_etudiant(
            "VISI003", "Etudiant", "Suspendu", utilisateur_suspendu,
            statut="SUSPENDU",
        )

        response = self.client.get(reverse("rechercher_etudiants"))

        self.assertEqual(response.status_code, 200)
        resultats = list(response.context["etudiants"])
        self.assertEqual([e.id_etudiant for e in resultats], [self.etudiant_cible.id_etudiant])
