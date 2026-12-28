from django.db import models
from django.db.models import Q

from accounts.models import Etudiant, Administrateur
from projects.models import Projet
from messaging.models import Message, Conversation
from django.core.exceptions import ValidationError

class FavoriEtudiant(models.Model):
    id_favori_etudiant = models.BigAutoField(primary_key=True)
    date_ajout = models.DateTimeField()

    id_etudiant_auteur = models.ForeignKey(
        Etudiant,
        on_delete=models.CASCADE,
        db_column="id_etudiant_auteur",
        related_name="favoris_ajoutes",
  )

    id_etudiant_cible = models.ForeignKey(
        Etudiant,
        on_delete=models.CASCADE,
        db_column="id_etudiant_cible",
        related_name="favoris_recus",
    )

    class Meta:
        db_table = "favori_etudiant"
        constraints = [
            models.UniqueConstraint(
                fields=["id_etudiant_auteur", "id_etudiant_cible"],
                name="unique_favori_etudiant",
            ),
            models.CheckConstraint(
                condition=~Q(id_etudiant_auteur=models.F("id_etudiant_cible")),
                name="favori_etudiant_auteur_different_cible",
            ),
        ]
        verbose_name = "Favori étudiant"
        verbose_name_plural = "Favoris étudiants"

    def __str__(self):
        return f"{self.id_etudiant_auteur} → {self.id_etudiant_cible}"


class FavoriProjet(models.Model):
    id_favori_projet = models.BigAutoField(primary_key=True)
    date_ajout = models.DateTimeField()

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.CASCADE,
        db_column="id_etudiant",
    )

    id_projet = models.ForeignKey(
        Projet, on_delete=models.PROTECT, db_column="id_projet"
    )

    class Meta:
        db_table = "favori_projet"
        constraints = [
            models.UniqueConstraint(
                fields=["id_etudiant", "id_projet"], name="unique_favori_projet"
            )
        ]
        verbose_name = "Favori projet"
        verbose_name_plural = "Favoris projets"

    def __str__(self):
        return f"{self.id_etudiant} - {self.id_projet}"


class Notification(models.Model):
    id_notification = models.BigAutoField(primary_key=True)
    type_notification = models.CharField(max_length=30)
    contenu = models.TextField()
    date_creation = models.DateTimeField()
    date_lecture = models.DateTimeField(null=True, blank=True)

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.CASCADE,
        db_column="id_etudiant",
    )

    class Meta:
        db_table = "notification"
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"

    def __str__(self):
        return f"Notification {self.id_notification}"


class Signalement(models.Model):
    id_signalement = models.BigAutoField(primary_key=True)
    motif = models.CharField(max_length=100)
    description = models.TextField()
    date_signalement = models.DateTimeField()
    STATUT_TRAITEMENT = [
        ("EN_ATTENTE", "En attente"),
        ("EN_COURS", "En cours"),
        ("TRAITE", "Traité"),
    ]

    statut_traitement = models.CharField(
        max_length=20,
        choices=STATUT_TRAITEMENT,
        default="EN_ATTENTE",
    )
    date_traitement = models.DateTimeField(null=True, blank=True)

    id_etudiant_auteur = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="id_etudiant_auteur",
        related_name="signalements_effectues",
    )

    id_admin = models.ForeignKey(
        Administrateur,
        on_delete=models.PROTECT,
        db_column="id_admin",
        null=True,
        blank=True,
    )

    id_etudiant_cible = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="id_etudiant_cible",
        related_name="signalements_recus",
    )

    id_message_cible = models.ForeignKey(
        Message,
        on_delete=models.PROTECT,
        db_column="id_message_cible",
        null=True,
        blank=True,
    )

    id_conversation_cible = models.ForeignKey(
        Conversation,
        on_delete=models.PROTECT,
        db_column="id_conversation_cible",
        null=True,
        blank=True,
    )

    id_projet_cible = models.ForeignKey(
        Projet,
        on_delete=models.PROTECT,
        db_column="id_projet_cible",
        null=True,
        blank=True,
    )
    cible_anonymisee = models.BooleanField(default=False)
    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        id_etudiant_cible__isnull=False,
                        id_message_cible__isnull=True,
                        id_conversation_cible__isnull=True,
                        id_projet_cible__isnull=True,
                        cible_anonymisee=False,
                    )
                    | Q(
                        id_etudiant_cible__isnull=True,
                        id_message_cible__isnull=False,
                        id_conversation_cible__isnull=True,
                        id_projet_cible__isnull=True,
                        cible_anonymisee=False,
                    )
                    | Q(
                        id_etudiant_cible__isnull=True,
                        id_message_cible__isnull=True,
                        id_conversation_cible__isnull=False,
                        id_projet_cible__isnull=True,
                        cible_anonymisee=False,
                    )
                    | Q(
                        id_etudiant_cible__isnull=True,
                        id_message_cible__isnull=True,
                        id_conversation_cible__isnull=True,
                        id_projet_cible__isnull=False,
                        cible_anonymisee=False,
                    )
                    | Q(
                        id_etudiant_cible__isnull=True,
                        id_message_cible__isnull=True,
                        id_conversation_cible__isnull=True,
                        id_projet_cible__isnull=True,
                        cible_anonymisee=True,
                    )
                ),
                name="signalement_exactement_une_cible",
            )
        ]

    def clean(self):
        super().clean()

        nombre_cibles = sum([
            self.id_etudiant_cible_id is not None,
            self.id_message_cible_id is not None,
            self.id_conversation_cible_id is not None,
            self.id_projet_cible_id is not None,
        ])

        if self.cible_anonymisee:
            if nombre_cibles != 0:
                raise ValidationError(
                    "Un signalement anonymisé ne doit avoir aucune cible associée."
                )
        elif nombre_cibles != 1:
            raise ValidationError(
                "Un signalement doit avoir exactement une cible."
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Signalement {self.id_signalement}"


class DecisionModeration(models.Model):
    id_decision = models.BigAutoField(primary_key=True)
    type_decision = models.CharField(max_length=30)
    motif_decision = models.TextField()
    date_decision = models.DateTimeField()
    date_fin = models.DateTimeField(null=True, blank=True)

    id_signalement = models.ForeignKey(
        Signalement, on_delete=models.PROTECT, db_column="id_signalement"
    )

    id_admin = models.ForeignKey(
        Administrateur, on_delete=models.PROTECT, db_column="id_admin"
    )

    class Meta:
        db_table = "decision_moderation"
        verbose_name = "Décision de modération"
        verbose_name_plural = "Décisions de modération"

    def __str__(self):
        return f"Décision {self.id_decision}"
