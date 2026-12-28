
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import DemandeSuppressionCompte
from accounts.services_suppression import anonymiser_etudiant


class Command(BaseCommand):
    help = (
        "Traite les demandes de suppression dont "
        "le délai de 30 jours est arrivé à échéance."
    )

    def handle(self, *args, **options):
        maintenant = timezone.now()

        demandes = DemandeSuppressionCompte.objects.filter(
            statut="EN_ATTENTE",
            date_suppression_prevue__lte=maintenant,
            id_etudiant__isnull=False,
        ).values_list(
            "id_demande_suppression",
            flat=True,
        )

        nombre_execute = 0
        nombre_erreur = 0

        for demande_id in demandes.iterator():
            try:
                with transaction.atomic():
                    demande = (
                        DemandeSuppressionCompte.objects
                        .select_for_update()
                        .get(pk=demande_id)
                    )

                    # Vérification après verrouillage.
                    if demande.statut != "EN_ATTENTE":
                        continue

                    if demande.date_suppression_prevue > timezone.now():
                        continue

                    if demande.id_etudiant_id is None:
                        continue

                    anonymiser_etudiant(
                        demande.id_etudiant_id
                    )

                    demande.statut = "EXECUTEE"
                    demande.save(update_fields=["statut"])

                    nombre_execute += 1

            except Exception as erreur:
                nombre_erreur += 1
                self.stderr.write(
                    self.style.ERROR(
                        f"Demande {demande_id} : {erreur}"
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Demandes exécutées : {nombre_execute}"
            )
        )

        if nombre_erreur:
            self.stderr.write(
                self.style.WARNING(
                    f"Demandes en erreur : {nombre_erreur}"
                )
            )
