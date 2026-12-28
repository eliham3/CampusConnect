from django.db import models
from django.db.models import Q, F
from django.core.exceptions import ValidationError
from accounts.models import Etudiant, Competence


class ProfilAccompagnement(models.Model):

    TYPES = [
        ("TUTORAT", "Tutorat"),
        ("MENTORAT", "Mentorat"),
    ]

    STATUTS = [
        ("ACTIF", "Actif"),
        ("EN_PAUSE", "En pause"),
    ]

    id_profil_accompagnement = models.BigAutoField(primary_key=True)
    type_accompagnement = models.CharField(max_length=20, choices=TYPES)
    presentation = models.TextField(null=True, blank=True)
    capacite_max = models.SmallIntegerField()
    statut_profil = models.CharField(
        max_length=20,
        choices=STATUTS,
        default="ACTIF",
    )

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="id_etudiant",
        related_name="profils_accompagnement",
    )
    class Meta:
        db_table = "profil_accompagnement"
        constraints = [
            models.CheckConstraint(
                condition=Q(capacite_max__gte=1),
                name="profil_accompagnement_capacite_min_1",
            ),
            models.UniqueConstraint(
                fields=["id_etudiant", "type_accompagnement"],
                name="unique_profil_etudiant_type_accompagnement",
            ),
        ]
        verbose_name = "Profil d'accompagnement"
        verbose_name_plural = "Profils d'accompagnement"

    def __str__(self):
        return f"{self.id_etudiant} - {self.type_accompagnement}"


class DemandeAccompagnement(models.Model):

    STATUTS = [
        ("EN_ATTENTE", "En attente"),
        ("EN_LISTE_ATTENTE", "En liste d'attente"),
        ("ACCEPTEE", "Acceptée"),
        ("REFUSEE", "Refusée"),
        ("ANNULEE", "Annulée"),
    ]

    id_demande_accompagnement = models.BigAutoField(primary_key=True)
    objectifs = models.TextField()
    date_demande = models.DateTimeField()
    date_expiration = models.DateTimeField()
    renouvellement_effectue = models.BooleanField(default=False)
    statut_demande = models.CharField(
        max_length=20,
        choices=STATUTS,
        default="EN_ATTENTE",
    )

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="id_etudiant",
    )

    id_profil_accompagnement = models.ForeignKey(
        ProfilAccompagnement,
        on_delete=models.PROTECT,
        db_column="id_profil_accompagnement",
    )

    class Meta:
        db_table = "demande_accompagnement"
        constraints = [
            models.CheckConstraint(
                condition=Q(date_expiration__gt=F("date_demande")),
                name="demande_accompagnement_expiration_apres_demande",
            )
        ]
        verbose_name = "Demande d'accompagnement"
        verbose_name_plural = "Demandes d'accompagnement"

    def clean(self):
        super().clean()

        if (
            self.date_demande
            and self.date_expiration
            and self.date_expiration <= self.date_demande
        ):
            raise ValidationError({
                "date_expiration": (
                    "La date d'expiration doit être postérieure "
                    "à la date de demande."
                )
            })

    def __str__(self):
        return f"Demande {self.id_demande_accompagnement}"


class Accompagnement(models.Model):

    MODALITES = [
        ("PRESENTIEL", "Présentiel"),
        ("DISTANCIEL", "Distanciel"),
        ("HYBRIDE", "Hybride"),
    ]

    STATUTS = [
        ("EN_COURS", "En cours"),
        ("TERMINE", "Terminé"),
        ("ANNULE", "Annulé"),
    ]

    id_accompagnement = models.BigAutoField(primary_key=True)
    date_creation = models.DateTimeField()
    date_debut = models.DateField(null=True, blank=True)
    date_fin = models.DateField(null=True, blank=True)
    modalite = models.CharField(max_length=20, choices=MODALITES)
    statut_accompagnement = models.CharField(
        max_length=20,
        choices=STATUTS,
        default="EN_COURS",
    )

    id_demande_accompagnement = models.OneToOneField(
        DemandeAccompagnement,
        on_delete=models.PROTECT,
        db_column="id_demande_accompagnement",
    )

    class Meta:
        db_table = "accompagnement"
        verbose_name = "Accompagnement"
        verbose_name_plural = "Accompagnements"
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(date_fin__isnull=True)
                    | Q(date_debut__isnull=True)
                    | Q(date_fin__gte=F("date_debut"))
                ),
                name="accompagnement_date_fin_apres_debut",
            )
        ]

    def __str__(self):
        return f"Accompagnement {self.id_accompagnement}"


class Concerner(models.Model):
    pk = models.CompositePrimaryKey("id_demande_accompagnement", "id_competence")

    id_demande_accompagnement = models.ForeignKey(
        DemandeAccompagnement,
        on_delete=models.PROTECT,
        db_column="id_demande_accompagnement",
    )

    id_competence = models.ForeignKey(
        Competence, on_delete=models.PROTECT, db_column="id_competence"
    )

    class Meta:
        db_table = "concerner"
        verbose_name = "Compétence concernée"
        verbose_name_plural = "Compétences concernées"

    def __str__(self):
        return f"{self.id_demande_accompagnement} - " f"{self.id_competence}"
