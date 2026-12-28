from django.db import models
from django.core.exceptions import ValidationError
from accounts.models import Etudiant, Administrateur, Competence


class CategorieCompetence(models.Model):
    id_categorie = models.BigAutoField(primary_key=True)
    libelle_categorie = models.CharField(max_length=120)
    description = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "categorie_competence"
        verbose_name = "Catégorie de compétence"
        verbose_name_plural = "Catégories de compétences"
        constraints = [
            models.UniqueConstraint(
                fields=["libelle_categorie"],
                name="unique_libelle_categorie_competence",
        )
    ]

    def __str__(self):
        return self.libelle_categorie


class PropositionCompetence(models.Model):

    STATUTS = [
        ("EN_ATTENTE", "En attente"),
        ("ACCEPTEE", "Acceptée"),
        ("REFUSEE", "Refusée"),
    ]

    id_proposition = models.BigAutoField(primary_key=True)
    libelle_propose = models.CharField(max_length=120)
    description = models.TextField(null=True, blank=True)
    date_proposition = models.DateTimeField()
    statut_proposition = models.CharField(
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

    id_admin = models.ForeignKey(
        Administrateur,
        on_delete=models.PROTECT,
        db_column="id_admin",
        null=True,
        blank=True
    )

    class Meta:
        db_table = "proposition_competence"
        verbose_name = "Proposition de compétence"
        verbose_name_plural = "Propositions de compétences"

    def clean(self):
        super().clean()

        if not self.libelle_propose or not self.libelle_propose.strip():
            raise ValidationError({
                "libelle_propose": "Le libellé de la compétence est obligatoire."
            })

        self.libelle_propose = self.libelle_propose.strip()

    def __str__(self):
        return self.libelle_propose

class Classer(models.Model):
    pk = models.CompositePrimaryKey(
        "id_categorie",
        "id_competence"
    )

    id_categorie = models.ForeignKey(
        CategorieCompetence,
        on_delete=models.PROTECT,
        db_column="id_categorie"
    )

    id_competence = models.ForeignKey(
        Competence,
        on_delete=models.PROTECT,
        db_column="id_competence"
    )

    class Meta:
        db_table = "classer"

    def __str__(self):
        return f"{self.id_competence} - {self.id_categorie}"
