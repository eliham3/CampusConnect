from django.db import models
from django.db.models import Q
from django.db import transaction
from django.core.exceptions import ValidationError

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
        Equipe, on_delete=models.PROTECT, db_column="id_equipe", null=True, blank=True
    )

    id_accompagnement = models.OneToOneField(
        Accompagnement,
        on_delete=models.PROTECT,
        db_column="id_accompagnement",
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "conversation"
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(type_conversation="PRIVEE", id_equipe__isnull=True)
                    | Q(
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
        return f"Conversation {self.id_conversation} ({self.type_conversation})"

    def verifier_nombre_participants(self):
        nombre = ParticipationConversation.objects.filter(
            id_conversation=self, statut_participation="ACTIF"
        ).count()

        if self.type_conversation == "PRIVEE" and nombre != 2:
            raise models.ValidationError(
                "Une conversation privée doit avoir exactement deux participants actifs."
            )

        if self.type_conversation == "EQUIPE" and nombre < 2:
            raise models.ValidationError(
                "Une conversation d'équipe doit avoir au moins deux participants actifs."
            )


class ParticipationConversation(models.Model):

    STATUTS = [
        ("ACTIF", "Actif"),
        ("INACTIF", "Inactif"),
    ]

    id_participation = models.BigAutoField(primary_key=True)
    date_adhesion = models.DateTimeField()
    date_depart = models.DateTimeField(null=True, blank=True)
    statut_participation = models.CharField(max_length=20, choices=STATUTS)

    id_etudiant = models.ForeignKey(
        Etudiant, on_delete=models.PROTECT, db_column="id_etudiant"
    )

    id_conversation = models.ForeignKey(
        Conversation, on_delete=models.PROTECT, db_column="id_conversation"
    )

    class Meta:
        db_table = "participation_conversation"
        constraints = [
            models.UniqueConstraint(
                fields=["id_etudiant", "id_conversation"],
                condition=Q(statut_participation="ACTIF"),
                name="unique_participation_active_conversation",
            )
        ]
        verbose_name = "Participation à une conversation"
        verbose_name_plural = "Participations aux conversations"

    def save(self, *args, **kwargs):
        with transaction.atomic():
            Conversation.objects.select_for_update().get(
                pk=self.id_conversation_id
            )

            if self.statut_participation == "ACTIF":
                participation_existante = ParticipationConversation.objects.filter(
                    id_etudiant=self.id_etudiant,
                    id_conversation=self.id_conversation,
                    statut_participation="ACTIF",
                ).exclude(pk=self.pk)

                if participation_existante.exists():
                    raise ValidationError(
                        "Cet étudiant possède déjà une participation active "
                        "à cette conversation."
                    )

            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.id_etudiant} - " f"{self.id_conversation}"


class Message(models.Model):

    STATUTS = [
        ("ENVOYE", "Envoyé"),
        ("LU", "Lu"),
        ("SUPPRIME", "Supprimé"),
    ]

    id_message = models.BigAutoField(primary_key=True)
    contenu = models.TextField()
    date_envoi = models.DateTimeField()
    statut_message = models.CharField(max_length=20, choices=STATUTS)

    id_conversation = models.ForeignKey(
        Conversation, on_delete=models.PROTECT, db_column="id_conversation"
    )

    id_etudiant = models.ForeignKey(
        Etudiant, on_delete=models.PROTECT, db_column="id_etudiant"
    )

    class Meta:
        db_table = "message"
        verbose_name = "Message"
        verbose_name_plural = "Messages"

    def __str__(self):
        return f"Message {self.id_message}"
