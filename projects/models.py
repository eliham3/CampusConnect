from django.db import models
from django.db.models import Q
from django.core.exceptions import ValidationError
from accounts.models import Etudiant, Competence


class Equipe(models.Model):
    id_equipe = models.BigAutoField(primary_key=True)
    date_creation = models.DateTimeField()
    STATUTS = [
        ("ACTIVE", "Active"),
        ("INACTIVE", "Inactive"),
        ("DISSOUTE", "Dissoute"),
    ]

    statut_equipe = models.CharField(
        max_length=20,
        choices=STATUTS,
        default="ACTIVE",
    )

    class Meta:
        db_table = "equipe"
        verbose_name = "Équipe"
        verbose_name_plural = "Équipes"

    def __str__(self):
        return f"Équipe {self.id_equipe}"


class Projet(models.Model):

    MODALITES = [
        ("PRESENTIEL", "Présentiel"),
        ("DISTANCIEL", "Distanciel"),
        ("HYBRIDE", "Hybride"),
    ]

    STATUTS = [
        ("RECRUTEMENT", "Recrutement"),
        ("EN_COURS", "En cours"),
        ("TERMINE", "Terminé"),
        ("ANNULE", "Annulé"),
        ("EN_ATTENTE_ADMIN", "En attente de décision administrative"),
    ]

    id_projet = models.BigAutoField(primary_key=True)
    titre = models.CharField(max_length=180)
    description = models.TextField()
    categorie = models.CharField(max_length=50)
    objectifs = models.TextField()
    taille_equipe_max = models.SmallIntegerField()
    modalite = models.CharField(max_length=20, choices=MODALITES)
    date_publication = models.DateTimeField()
    date_modification = models.DateTimeField(null=True, blank=True)
    statut = models.CharField(
        max_length=20,
        choices=STATUTS,
        default="RECRUTEMENT",
    )

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        db_column="id_etudiant",
        null=True,
        blank=True,
        related_name="projets_crees",
    )

    id_equipe = models.OneToOneField(
        Equipe,
        on_delete=models.PROTECT,
        db_column="id_equipe",
    )

    class Meta:
        db_table = "projet"
        constraints = [
            models.CheckConstraint(
                condition=Q(taille_equipe_max__gte=1), name="projet_taille_equipe_min_1"
            )
        ]
        verbose_name = "Projet"
        verbose_name_plural = "Projets"

    def __str__(self):
        return self.titre


class Candidature(models.Model):

    STATUTS = [
        ("EN_ATTENTE", "En attente"),
        ("ACCEPTEE", "Acceptée"),
        ("REFUSEE", "Refusée"),
    ]

    id_candidature = models.BigAutoField(primary_key=True)
    date_candidature = models.DateTimeField()
    date_decision = models.DateTimeField(null=True, blank=True)
    motivation = models.TextField()
    statut_candidature = models.CharField(
        max_length=20,
        choices=STATUTS,
        default="EN_ATTENTE",
    )

    id_projet = models.ForeignKey(
        Projet, on_delete=models.PROTECT, db_column="id_projet"
    )

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="id_etudiant",
    )

    class Meta:
        db_table = "candidature"
        constraints = [
            models.UniqueConstraint(
                fields=["id_projet", "id_etudiant"],
                name="unique_candidature_projet_etudiant",
            )
        ]
        verbose_name = "Candidature"
        verbose_name_plural = "Candidatures"

    def clean(self):
        super().clean()

        if self.statut_candidature == "EN_ATTENTE":
            if self.date_decision is not None:
                raise ValidationError({
                    "date_decision": (
                        "Une candidature en attente ne doit pas "
                        "avoir de date de décision."
                    )
                })
        elif self.date_decision is None:
            raise ValidationError({
                "date_decision": (
                    "Une candidature acceptée ou refusée doit "
                    "avoir une date de décision."
                )
            })

    def __str__(self):
        return f"Candidature {self.id_candidature}"


class Participer(models.Model):
    pk = models.CompositePrimaryKey("id_etudiant", "id_equipe")

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.CASCADE,
        db_column="id_etudiant",
    )

    id_equipe = models.ForeignKey(
        Equipe, on_delete=models.PROTECT, db_column="id_equipe"
    )

    ROLES = [
        ("RESPONSABLE", "Responsable"),
        ("MEMBRE", "Membre"),
    ]

    STATUTS = [
        ("ACTIF", "Actif"),
        ("RETIRE", "Retiré"),
        ("QUITTE", "A quitté l'équipe"),
    ]

    date_adhesion = models.DateTimeField()
    role_membre = models.CharField(max_length=20, choices=ROLES)
    statut_participation = models.CharField(max_length=20, choices=STATUTS)

    class Meta:
        db_table = "participer"
        verbose_name = "Participation"
        verbose_name_plural = "Participations"

    def __str__(self):
        return f"{self.id_etudiant} - {self.id_equipe}"


class TransfertResponsabilite(models.Model):
    STATUTS = [
        ("EN_ATTENTE", "En attente"),
        ("ACCEPTE", "Accepté"),
        ("REFUSE", "Refusé"),
    ]

    id_transfert = models.BigAutoField(primary_key=True)

    id_equipe = models.ForeignKey(
        Equipe,
        on_delete=models.PROTECT,
        db_column="id_equipe",
    )

    responsable_actuel = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transferts_proposes",
        db_column="responsable_actuel",
    )

    successeur = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transferts_recus",
        db_column="successeur",
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUTS,
        default="EN_ATTENTE",
    )

    date_demande = models.DateTimeField()
    date_decision = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "transfert_responsabilite"

    def clean(self):
        super().clean()

        if (
            self.responsable_actuel_id is not None
            and self.successeur_id is not None
            and self.responsable_actuel_id == self.successeur_id
        ):
            raise ValidationError(
                "Le responsable actuel ne peut pas être son propre successeur."
            )

    def __str__(self):
        return f"Transfert {self.id_transfert} - {self.id_equipe}"


class RechercherProjetCompetence(models.Model):
    pk = models.CompositePrimaryKey("id_projet", "id_competence")

    id_projet = models.ForeignKey(
        Projet, on_delete=models.PROTECT, db_column="id_projet"
    )

    id_competence = models.ForeignKey(
        Competence, on_delete=models.PROTECT, db_column="id_competence"
    )

    class Meta:
        db_table = "rechercher_projet_competence"
        verbose_name = "Compétence recherchée pour un projet"
        verbose_name_plural = "Compétences recherchées pour les projets"

    def __str__(self):
        return f"{self.id_projet} - {self.id_competence}"
