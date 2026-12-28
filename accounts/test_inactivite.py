from datetime import timedelta

from django.core import mail
from django.core.management import call_command
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import Etudiant, Niveau, Programme, Utilisateur
from accounts.middleware import MiseAJourActiviteMiddleware
from accounts.services import generer_jeton_reactivation_inactivite


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="CampusConnect <noreply@example.test>",
    SITE_URL="https://campusconnect.example.test",
)
class GestionInactiviteTest(TestCase):
    def setUp(self):
        self.utilisateur = Utilisateur.objects.create_user(
            email="inactif@example.test",
            password="TestPassword123!",
            type_compte="ETUDIANT",
        )
        programme = Programme.objects.create(libelle_programme="Informatique")
        niveau = Niveau.objects.create(libelle_niveau="L3")
        self.etudiant = Etudiant.objects.create(
            nom="Test",
            prenom="Etudiant",
            matricule="INACTIF001",
            statut_compte="ACTIF",
            date_inscription=timezone.now(),
            id_programme=programme,
            id_niveau=niveau,
            id_utilisateur=self.utilisateur,
        )

    def test_envoie_avertissement_apres_12_mois_et_enregistre_le_delai(self):
        maintenant = timezone.now()
        self.utilisateur.date_derniere_activite = maintenant - timedelta(days=366)
        self.utilisateur.save(update_fields=["date_derniere_activite"])

        call_command("traiter_comptes")

        self.utilisateur.refresh_from_db()
        self.assertEqual(len(mail.outbox), 1)
        self.assertIsNotNone(self.utilisateur.date_notification_inactivite)
        self.assertIsNotNone(self.utilisateur.date_limite_confirmation_inactivite)
        self.assertAlmostEqual(
            (self.utilisateur.date_limite_confirmation_inactivite
             - self.utilisateur.date_notification_inactivite).total_seconds(),
            30 * 24 * 60 * 60,
            delta=2,
        )
        self.assertIn("https://campusconnect.example.test/accounts/confirmer-activite/", mail.outbox[0].body)

    def test_ne_notifie_pas_un_compte_actif_depuis_moins_de_12_mois(self):
        self.utilisateur.date_derniere_activite = timezone.now() - timedelta(days=364)
        self.utilisateur.save(update_fields=["date_derniere_activite"])

        call_command("traiter_comptes")

        self.assertEqual(len(mail.outbox), 0)
        self.utilisateur.refresh_from_db()
        self.assertIsNone(self.utilisateur.date_notification_inactivite)

    def test_desactive_compte_apres_expiration_du_delai(self):
        maintenant = timezone.now()
        self.utilisateur.date_notification_inactivite = maintenant - timedelta(days=31)
        self.utilisateur.date_limite_confirmation_inactivite = maintenant - timedelta(seconds=1)
        self.utilisateur.save(update_fields=[
            "date_notification_inactivite",
            "date_limite_confirmation_inactivite",
        ])

        call_command("traiter_comptes")

        self.utilisateur.refresh_from_db()
        self.assertFalse(self.utilisateur.is_active)

    def test_confirmation_valide_reinitialise_les_dates(self):
        maintenant = timezone.now()
        self.utilisateur.date_notification_inactivite = maintenant - timedelta(days=1)
        self.utilisateur.date_limite_confirmation_inactivite = maintenant + timedelta(days=29)
        self.utilisateur.save(update_fields=[
            "date_notification_inactivite",
            "date_limite_confirmation_inactivite",
        ])
        from django.core import signing
        token = signing.dumps(
            {
                "utilisateur_id": self.utilisateur.pk,
                "date_notification": int(self.utilisateur.date_notification_inactivite.timestamp()),
            },
            salt="campusconnect.confirmation_activite",
        )

        response_get = self.client.get(reverse("confirmer_activite", kwargs={"token": token}))
        self.assertEqual(response_get.status_code, 200)
        self.utilisateur.refresh_from_db()
        self.assertIsNotNone(self.utilisateur.date_notification_inactivite)

        response_post = self.client.post(reverse("confirmer_activite", kwargs={"token": token}))
        self.assertEqual(response_post.status_code, 200)
        self.utilisateur.refresh_from_db()
        self.assertIsNone(self.utilisateur.date_notification_inactivite)
        self.assertIsNone(self.utilisateur.date_limite_confirmation_inactivite)
        self.assertGreater(self.utilisateur.date_derniere_activite, maintenant - timedelta(seconds=5))

    def test_middleware_actualise_la_derniere_activite(self):
        ancienne_date = timezone.now() - timedelta(days=20)
        self.utilisateur.date_derniere_activite = ancienne_date
        self.utilisateur.save(update_fields=["date_derniere_activite"])

        request = RequestFactory().get("/accounts/mon-profil/")
        request.user = self.utilisateur
        middleware = MiseAJourActiviteMiddleware(lambda req: None)
        middleware(request)

        self.utilisateur.refresh_from_db()
        self.assertGreater(self.utilisateur.date_derniere_activite, ancienne_date)

    def test_jeton_invalide_est_refuse(self):
        response = self.client.get(reverse("confirmer_activite", kwargs={"token": "jeton-invalide"}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/confirmation_activite_invalide.html")


    def _desactiver_pour_inactivite(self):
        maintenant = timezone.now()
        self.utilisateur.is_active = False
        self.utilisateur.date_notification_inactivite = maintenant - timedelta(days=31)
        self.utilisateur.date_limite_confirmation_inactivite = maintenant - timedelta(days=1)
        self.utilisateur.save(update_fields=[
            "is_active", "date_notification_inactivite",
            "date_limite_confirmation_inactivite",
        ])

    def test_demande_reactivation_envoie_un_email_pour_compte_eligible(self):
        self._desactiver_pour_inactivite()
        response = self.client.post(
            reverse("demander_reactivation_inactivite"),
            {"email": self.utilisateur.email},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("reactivation-inactivite/confirmer/", mail.outbox[0].body)

    def test_demande_reactivation_ne_revele_pas_un_compte_non_eligible(self):
        response = self.client.post(
            reverse("demander_reactivation_inactivite"),
            {"email": self.utilisateur.email},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_confirmation_reactive_compte_desactive_pour_inactivite(self):
        self._desactiver_pour_inactivite()
        token = generer_jeton_reactivation_inactivite(self.utilisateur)
        url = reverse("confirmer_reactivation_inactivite", kwargs={"token": token})

        response_get = self.client.get(url)
        self.assertEqual(response_get.status_code, 200)
        self.utilisateur.refresh_from_db()
        self.assertFalse(self.utilisateur.is_active)

        response_post = self.client.post(url)
        self.assertEqual(response_post.status_code, 200)
        self.utilisateur.refresh_from_db()
        self.assertTrue(self.utilisateur.is_active)
        self.assertIsNone(self.utilisateur.date_notification_inactivite)
        self.assertIsNone(self.utilisateur.date_limite_confirmation_inactivite)

    def test_reactivation_refuse_compte_desactive_volontairement(self):
        self._desactiver_pour_inactivite()
        self.utilisateur.desactive_par_etudiant = True
        self.utilisateur.save(update_fields=["desactive_par_etudiant"])
        token = generer_jeton_reactivation_inactivite(self.utilisateur)
        response = self.client.post(
            reverse("confirmer_reactivation_inactivite", kwargs={"token": token})
        )
        self.assertEqual(response.status_code, 400)
        self.utilisateur.refresh_from_db()
        self.assertFalse(self.utilisateur.is_active)

    def test_reactivation_refuse_compte_suspendu_par_administration(self):
        self._desactiver_pour_inactivite()
        self.etudiant.statut_compte = "SUSPENDU"
        self.etudiant.save()
        response = self.client.post(
            reverse("demander_reactivation_inactivite"),
            {"email": self.utilisateur.email},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_reactivation_refuse_jeton_invalide(self):
        response = self.client.post(
            reverse("confirmer_reactivation_inactivite", kwargs={"token": "invalide"})
        )
        self.assertEqual(response.status_code, 400)

    def test_jeton_reactivation_est_a_usage_unique(self):
        self._desactiver_pour_inactivite()
        token = generer_jeton_reactivation_inactivite(self.utilisateur)
        url = reverse("confirmer_reactivation_inactivite", kwargs={"token": token})
        self.client.post(url)
        self.utilisateur.refresh_from_db()
        self.assertTrue(self.utilisateur.is_active)
        response_second = self.client.post(url)
        self.assertEqual(response_second.status_code, 400)
