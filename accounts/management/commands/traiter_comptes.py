
import logging
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from accounts.models import Utilisateur
from accounts.services import (
    envoyer_email_confirmation_activite,
    generer_jeton_confirmation_activite,
)


logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = (
        "Envoie les avertissements d'inactivité et désactive "
        "les comptes sans confirmation après 30 jours."
    )

    def handle(self, *args, **options):
        maintenant = timezone.now()

        self.envoyer_avertissements(maintenant)
        self.desactiver_comptes_expires(maintenant)

    def envoyer_avertissements(self, maintenant):
        """
        Envoie un avertissement aux étudiants inactifs
        depuis au moins 12 mois.
        """

        limite_inactivite = maintenant - timedelta(days=365)

        utilisateurs = Utilisateur.objects.filter(
            type_compte="ETUDIANT",
            is_active=True,
            desactive_par_etudiant=False,
            date_derniere_activite__lte=limite_inactivite,
            date_notification_inactivite__isnull=True,
            date_limite_confirmation_inactivite__isnull=True,
            etudiant__statut_compte="ACTIF",
        ).select_related("etudiant")

        nombre_envoye = 0

        for utilisateur in utilisateurs:
            try:
                with transaction.atomic():
                    utilisateur = (
                        Utilisateur.objects.select_for_update()
                        .select_related("etudiant")
                        .get(pk=utilisateur.pk)
                    )

                    # Vérification à nouveau après verrouillage.
                    if (
                        not utilisateur.is_active
                        or utilisateur.desactive_par_etudiant
                        or utilisateur.date_notification_inactivite
                        is not None
                        or utilisateur.date_limite_confirmation_inactivite
                        is not None
                        or utilisateur.date_derniere_activite
                        > maintenant - timedelta(days=365)
                    ):
                        continue

                    utilisateur.date_notification_inactivite = maintenant
                    utilisateur.date_limite_confirmation_inactivite = (
                        maintenant + timedelta(days=30)
                    )

                    token = generer_jeton_confirmation_activite(
                        utilisateur
                    )

                    chemin = reverse(
                        "confirmer_activite",
                        kwargs={"token": token},
                    )

                    site_url = getattr(settings, "SITE_URL", "").rstrip("/")

                    if not site_url:
                        raise ValueError(
                            "SITE_URL doit être défini dans settings.py."
                        )

                    lien_confirmation = f"{site_url}{chemin}"

                    resultat = envoyer_email_confirmation_activite(
                        utilisateur,
                        lien_confirmation,
                    )

                    if resultat:
                        utilisateur.save(
                            update_fields=[
                                "date_notification_inactivite",
                                "date_limite_confirmation_inactivite",
                            ]
                        )
                        nombre_envoye += 1
                    else:
                        self.stderr.write(
                            f"Avertissement non envoyé : "
                            f"{utilisateur.email}"
                        )

            except Exception:
                logger.exception(
                    "Erreur lors du traitement de l'inactivité "
                    "de l'utilisateur %s.",
                    utilisateur.pk,
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Nombre d'avertissements envoyés : {nombre_envoye}"
            )
        )

    def desactiver_comptes_expires(self, maintenant):
        """
        Désactive les comptes dont le délai de confirmation
        est dépassé.
        """

        utilisateurs = Utilisateur.objects.filter(
            type_compte="ETUDIANT",
            is_active=True,
            desactive_par_etudiant=False,
            date_notification_inactivite__isnull=False,
            date_limite_confirmation_inactivite__lte=maintenant,
        )

        nombre_desactive = 0

        for utilisateur in utilisateurs:
            with transaction.atomic():
                utilisateur = (
                    Utilisateur.objects.select_for_update()
                    .get(pk=utilisateur.pk)
                )

                if (
                    utilisateur.is_active
                    and not utilisateur.desactive_par_etudiant
                    and utilisateur.date_limite_confirmation_inactivite
                    and utilisateur.date_limite_confirmation_inactivite
                    <= maintenant
                ):
                    utilisateur.is_active = False
                    utilisateur.save(update_fields=["is_active"])
                    nombre_desactive += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Nombre de comptes désactivés : {nombre_desactive}"
            )
        )
