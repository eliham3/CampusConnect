
from django.db import models, transaction
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.models import Etudiant
from projects.models import Equipe
from mentoring.models import Accompagnement


class Conversation(models.Model):

    TYPES = [
        ("PRIVEE", "Privée"),
        ("EQUIPE", "Équipe"),
    ]

    id_conversation = models.BigAutoField(primary_key=True)
    type_conversation = models.CharField(max_length=20, choices=TYPES)
    date_creation = models.DateTimeField()

    id_equipe = models.OneToOneField(
        Equipe,
        on_delete=models.PROTECT,
        db_column="id_equipe",
        null=True,
        blank=True,
    )

    id_accompagnement = models.OneToOneField(
        Accompagnement,
        on_delete=models.PROTECT,
        db_column="id_accompagnement",
        null=True,
        blank=True,
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        type_conversation="PRIVEE",
                        id_equipe__isnull=True,
                    )
                    |
                    Q(
                        type_conversation="EQUIPE",
                        id_equipe__isnull=False,
                        id_accompagnement__isnull=True,
                    )
                ),
                name="conversation_type_equipe_coherent",
            )
        ]
        verbose_name = "Conversation"
        verbose_name_plural = "Conversations"

    def __str__(self):
        return (
            f"Conversation {self.id_conversation} "
            f"({self.type_conversation})"
        )

    def verifier_nombre_participants(self):
        nombre = ParticipationConversation.objects.filter(
            id_conversation=self,
            statut_participation="ACTIF",
            id_etudiant__isnull=False,
        ).count()

        if self.type_conversation == "PRIVEE" and nombre > 2:
            raise ValidationError(
                "Une conversation privée ne peut pas avoir "
                "plus de deux participants actifs."
            )

        if self.type_conversation == "EQUIPE" and nombre < 2:
            raise ValidationError(
                "Une conversation d'équipe doit avoir "
                "au moins deux participants actifs."
            )


class ParticipationConversation(models.Model):

    STATUTS = [
        ("ACTIF", "Actif"),
        ("INACTIF", "Inactif"),
    ]

    id_participation = models.BigAutoField(primary_key=True)
    date_adhesion = models.DateTimeField()
    date_depart = models.DateTimeField(null=True, blank=True)
    statut_participation = models.CharField(
        max_length=20,
        choices=STATUTS,
    )

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="id_etudiant",
    )

    id_conversation = models.ForeignKey(
        Conversation,
        on_delete=models.PROTECT,
        db_column="id_conversation",
    )

    class Meta:
        db_table = "participation_conversation"
        verbose_name = "Participation à une conversation"
        verbose_name_plural = "Participations aux conversations"

    def clean(self):
        super().clean()

        if self.date_adhesion and self.date_depart:
            if self.date_depart < self.date_adhesion:
                raise ValidationError({
                    "date_depart": (
                        "La date de départ ne peut pas précéder "
                        "la date d'adhésion."
                    )
                })

        if self.statut_participation == "ACTIF" and self.date_depart:
            raise ValidationError({
                "date_depart": (
                    "Une participation active ne doit pas "
                    "avoir de date de départ."
                )
            })

        if self.statut_participation == "INACTIF" and not self.date_depart:
            raise ValidationError({
                "date_depart": (
                    "Une participation inactive doit avoir "
                    "une date de départ."
                )
            })

    def save(self, *args, **kwargs):
        with transaction.atomic():
            conversation = Conversation.objects.select_for_update().get(
                pk=self.id_conversation_id
            )

            self.full_clean()

            if (
                self.statut_participation == "ACTIF"
                and self.id_etudiant_id is not None
            ):
                participation_existante = (
                    ParticipationConversation.objects.filter(
                        id_etudiant_id=self.id_etudiant_id,
                        id_conversation_id=self.id_conversation_id,
                        statut_participation="ACTIF",
                    ).exclude(pk=self.pk)
                )

                if participation_existante.exists():
                    raise ValidationError(
                        "Cet étudiant possède déjà une participation "
                        "active à cette conversation."
                    )

            if self.statut_participation == "ACTIF":
                nombre = ParticipationConversation.objects.filter(
                    id_conversation=conversation,
                    statut_participation="ACTIF",
                    id_etudiant__isnull=False,
                ).exclude(pk=self.pk).count()

                if conversation.type_conversation == "PRIVEE" and nombre >= 2:
                    raise ValidationError(
                        "Une conversation privée ne peut pas "
                        "avoir plus de deux participants actifs."
                    )

            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.id_etudiant} - {self.id_conversation}"


class Message(models.Model):

    STATUTS = [
        ("ENVOYE", "Envoyé"),
        ("LU", "Lu"),
        ("SUPPRIME", "Supprimé"),
    ]

    id_message = models.BigAutoField(primary_key=True)
    contenu = models.TextField()
    date_envoi = models.DateTimeField()
    statut_message = models.CharField(
        max_length=20,
        choices=STATUTS,
        default="ENVOYE",
    )

    id_conversation = models.ForeignKey(
        Conversation,
        on_delete=models.PROTECT,
        db_column="id_conversation",
    )

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="id_etudiant",
    )

    class Meta:
        db_table = "message"
        verbose_name = "Message"
        verbose_name_plural = "Messages"

    def clean(self):
        super().clean()

        if not self.contenu or not self.contenu.strip():
            raise ValidationError({
                "contenu": "Le contenu du message ne peut pas être vide."
            })

        self.contenu = self.contenu.strip()

        if self.id_etudiant_id and self.id_conversation_id:
            participation_active = ParticipationConversation.objects.filter(
                id_etudiant_id=self.id_etudiant_id,
                id_conversation_id=self.id_conversation_id,
                statut_participation="ACTIF",
            ).exists()

            if not participation_active:
                raise ValidationError({
                    "id_etudiant": (
                        "Seul un participant actif peut envoyer "
                        "un message dans cette conversation."
                    )
                })

    def save(self, *args, **kwargs):
        with transaction.atomic():
            Conversation.objects.select_for_update().get(
                pk=self.id_conversation_id
            )

            self.full_clean()
            super().save(*args, **kwargs)

    def __str__(self):
        return f"Message {self.id_message}"
