from django.core.exceptions import ValidationError
from django.db import models
from django.db import transaction
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager
from datetime import timedelta
from django.utils import timezone

def date_suppression_par_defaut():
    return timezone.now() + timedelta(days=30)
class UtilisateurManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("L'adresse email est obligatoire.")

        email = self.normalize_email(email)

        utilisateur = self.model(email=email, **extra_fields)

        utilisateur.set_password(password)
        utilisateur.save(using=self._db)

        return utilisateur

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("type_compte", "ADMINISTRATEUR")
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Un superutilisateur doit avoir is_staff=True.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Un superutilisateur doit avoir is_superuser=True.")

        if extra_fields.get("type_compte") != "ADMINISTRATEUR":
                    raise ValueError(
                        "Un superutilisateur doit avoir un compte de type ADMINISTRATEUR."
                    )
        return self.create_user(email, password, **extra_fields)
class Utilisateur(AbstractBaseUser, PermissionsMixin):

    TYPE_COMPTE = [
        ("ETUDIANT", "Étudiant"),
        ("ADMINISTRATEUR", "Administrateur"),
    ]

    id_utilisateur = models.BigAutoField(
        primary_key=True, db_column="id_utilisateur", serialize=False
    )
    email = models.EmailField(max_length=254, unique=True)

    password = models.CharField(max_length=255, db_column="mot_de_passe")

    type_compte = models.CharField(max_length=20, choices=TYPE_COMPTE)
    # Champs techniques nécessaires au fonctionnement de Django
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    desactive_par_etudiant = models.BooleanField(
        default=False,
    )
    date_derniere_activite = models.DateTimeField(
        default=timezone.now,
    )
    date_notification_inactivite = models.DateTimeField(
        null=True,
        blank=True,
    )

    date_limite_confirmation_inactivite = models.DateTimeField(
        null=True,
        blank=True,
    )

    objects = UtilisateurManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "utilisateur"

    def __str__(self):
        return self.email


class StructureUniversitaire(models.Model):
    """UFR ou structure de formation de l'université."""

    nom = models.CharField(max_length=150, unique=True)
    sigle = models.CharField(max_length=20, null=True, blank=True, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "structure_universitaire"
        ordering = ["nom"]
        verbose_name = "Structure universitaire"
        verbose_name_plural = "Structures universitaires"

    def __str__(self):
        return f"{self.sigle} - {self.nom}" if self.sigle else self.nom


class Filiere(models.Model):
    """Filière rattachée à une UFR ou structure universitaire."""

    structure = models.ForeignKey(
        StructureUniversitaire,
        on_delete=models.PROTECT,
        related_name="filieres",
    )
    nom = models.CharField(max_length=150)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "filiere"
        ordering = ["nom"]
        verbose_name = "Filière"
        verbose_name_plural = "Filières"
        constraints = [
            models.UniqueConstraint(
                fields=["structure", "nom"],
                name="unique_filiere_par_structure",
            )
        ]

    def __str__(self):
        return f"{self.nom} ({self.structure.sigle or self.structure.nom})"


class Programme(models.Model):

    id_programme = models.BigAutoField(primary_key=True, db_column="id_programme")

    libelle_programme = models.CharField(max_length=150)

    description = models.TextField(null=True, blank=True)

    filiere = models.ForeignKey(
        Filiere,
        on_delete=models.PROTECT,
        related_name="programmes",
        null=True,
        blank=True,
    )
    niveaux = models.ManyToManyField(
        "Niveau",
        blank=True,
        related_name="programmes",
    )

    class Meta:
        db_table = "programme"

    def __str__(self):
        return self.libelle_programme


class Niveau(models.Model):

    id_niveau = models.BigAutoField(primary_key=True, db_column="id_niveau")

    libelle_niveau = models.CharField(max_length=50)

    class Meta:
        db_table = "niveau"

    def __str__(self):
        return self.libelle_niveau


class Etudiant(models.Model):

    id_etudiant = models.BigAutoField(primary_key=True, db_column="id_etudiant")

    nom = models.CharField(max_length=100)

    prenom = models.CharField(max_length=150)

    matricule = models.CharField(max_length=50, unique=True)

    photo_profil = models.CharField(max_length=500, null=True, blank=True)

    afficher_photo_profil = models.BooleanField(default=False)
    afficher_centres_interet = models.BooleanField(default=False)
    afficher_disponibilites = models.BooleanField(default=False)
    afficher_competences_recherchees = models.BooleanField(default=False)

    statut_compte = models.CharField(
        max_length=30,
        choices=[
            ("EN_ATTENTE", "En attente"),
            ("ACTIF", "Actif"),
            ("SUSPENDU", "Suspendu"),
        ],
    )

    date_inscription = models.DateTimeField()

    id_programme = models.ForeignKey(
        Programme, on_delete=models.PROTECT, db_column="id_programme"
    )

    id_niveau = models.ForeignKey(
        Niveau, on_delete=models.PROTECT, db_column="id_niveau"
    )

    id_utilisateur = models.OneToOneField(
        Utilisateur, on_delete=models.PROTECT, db_column="id_utilisateur"
    )

    class Meta:
        db_table = "etudiant"

    def clean(self):
        super().clean()

        if (
            self.id_utilisateur is not None
            and self.id_utilisateur.type_compte != "ETUDIANT"
        ):
            raise ValidationError(
                "Un profil étudiant doit être associé à un compte de type ETUDIANT."
            )
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.prenom} {self.nom}"

class DemandeSuppressionCompte(models.Model):

    STATUTS = [
        ("EN_ATTENTE", "En attente"),
        ("ANNULEE", "Annulée"),
        ("EXECUTEE", "Exécutée"),
    ]

    id_demande_suppression = models.BigAutoField(
        primary_key=True,
        db_column="id_demande_suppression",
    )

    date_demande = models.DateTimeField(default=timezone.now)

    date_suppression_prevue = models.DateTimeField(
        default=date_suppression_par_defaut
    )

    date_annulation = models.DateTimeField(null=True, blank=True)

    statut = models.CharField(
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

    class Meta:
        db_table = "demande_suppression_compte"

    def clean(self):
        super().clean()

        if self.statut == "EN_ATTENTE" and self.id_etudiant_id:
            demande_existante = DemandeSuppressionCompte.objects.filter(
                id_etudiant_id=self.id_etudiant_id,
                statut="EN_ATTENTE",
            ).exclude(pk=self.pk)

            if demande_existante.exists():
                raise ValidationError(
                    "Cet étudiant possède déjà une demande de suppression en attente."
                )

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.id_etudiant_id:
                Etudiant.objects.select_for_update().get(
                    pk=self.id_etudiant_id
                )

            self.full_clean()
            super().save(*args, **kwargs)

    def __str__(self):
        if self.id_etudiant:
            identite = str(self.id_etudiant)
        else:
            identite = "Ancien membre"

        return f"Suppression de {identite} - {self.statut}"
class Administrateur(models.Model):

    id_admin = models.BigAutoField(primary_key=True, db_column="id_admin")

    nom = models.CharField(max_length=100)

    prenom = models.CharField(max_length=150)

    id_utilisateur = models.OneToOneField(
        Utilisateur, on_delete=models.PROTECT, db_column="id_utilisateur"
    )

    class Meta:
        db_table = "administrateur"

    def clean(self):
        super().clean()

        if (
            self.id_utilisateur is not None
            and self.id_utilisateur.type_compte != "ADMINISTRATEUR"
        ):
            raise ValidationError(
                "Un profil administrateur doit être associé à un compte de type ADMINISTRATEUR."
            )
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.prenom} {self.nom}"


class DemandeInscription(models.Model):
    id_demande = models.BigAutoField(primary_key=True, db_column="id_demande")
    photo_carte_etudiant = models.CharField(
        max_length=500,
        blank=True,
    )
    date_demande = models.DateTimeField()
    cgu_acceptee = models.BooleanField(default=False)
    politique_confidentialite_acceptee = models.BooleanField(default=False)
    informations_exactes_confirmees = models.BooleanField(default=False)
    date_consentement = models.DateTimeField(null=True, blank=True)
    statut_demande = models.CharField(
        max_length=30,
        choices=[
            ("EN_ATTENTE", "En attente"),
            ("ACCEPTEE", "Acceptée"),
            ("REFUSEE", "Refusée"),
        ],
        verbose_name="Statut de la demande",
    )
    date_decision = models.DateTimeField(null=True, blank=True)
    motif_rejet = models.TextField(null=True, blank=True)

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="id_etudiant",
    )
    etudiant_en_attente = models.OneToOneField(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        editable=False,
    )
    class Meta:
        db_table = "demande_inscription"

    def clean(self):
        super().clean()

        if self.statut_demande == "EN_ATTENTE":

            if self.id_etudiant_id:
                demande_existante = DemandeInscription.objects.filter(
                    id_etudiant_id=self.id_etudiant_id,
                    statut_demande="EN_ATTENTE",
                ).exclude(pk=self.pk)

                if demande_existante.exists():
                    raise ValidationError(
                        "Cet étudiant possède déjà une demande d'inscription en attente."
                    )

            if not self.cgu_acceptee:
                raise ValidationError("Les CGU doivent être acceptées.")

            if not self.politique_confidentialite_acceptee:
                raise ValidationError(
                    "La politique de confidentialité doit être acceptée."
                )

            if not self.informations_exactes_confirmees:
                raise ValidationError(
                    "La confirmation des informations est obligatoire."
                )

            if not self.date_consentement:
                raise ValidationError(
                    "La date du consentement est obligatoire."
                )

    def save(self, *args, **kwargs):
        with transaction.atomic():

            if self.id_etudiant_id:
                Etudiant.objects.select_for_update().get(
                    pk=self.id_etudiant_id
                )

            self.full_clean()

            if self.statut_demande == "EN_ATTENTE" and self.id_etudiant_id:
                self.etudiant_en_attente_id = self.id_etudiant_id
            else:
                self.etudiant_en_attente = None

            super().save(*args, **kwargs)

    def __str__(self):
        return f"Demande {self.id_demande} - {self.id_etudiant}"


class Examen(models.Model):
    id_examen = models.BigAutoField(primary_key=True, db_column="id_examen")
    date_examen = models.DateTimeField()
    decision = models.CharField(
        max_length=30,
        choices=[
            ("ACCEPTEE", "Acceptée"),
            ("REFUSEE", "Refusée"),
        ],
    )
    motif = models.TextField(null=True, blank=True)

    id_demande = models.ForeignKey(
        DemandeInscription, on_delete=models.PROTECT, db_column="id_demande"
    )

    id_admin = models.ForeignKey(
        Administrateur, on_delete=models.PROTECT, db_column="id_admin"
    )

    class Meta:
        db_table = "examen"
        constraints = [
            models.UniqueConstraint(
                fields=["id_demande"],
                name="un_examen_par_demande",
            ),
        ]

    def __str__(self):
        return f"Examen {self.id_examen} - {self.decision}"


class DemandeModificationMatricule(models.Model):

    STATUTS = [
        ("EN_ATTENTE", "En attente"),
        ("ACCEPTEE", "Acceptée"),
        ("REFUSEE", "Refusée"),
    ]

    id_demande_modification = models.BigAutoField(
        primary_key=True,
        db_column="id_demande_modification",
    )

    nouveau_matricule = models.CharField(max_length=50)

    photo_nouvelle_carte = models.CharField(
        max_length=500,
        blank=True,
    )

    date_demande = models.DateTimeField(default=timezone.now)

    statut_demande = models.CharField(
        max_length=30,
        choices=STATUTS,
        default="EN_ATTENTE",
    )

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="id_etudiant",
        related_name="demandes_modification_matricule",
    )

    etudiant_avec_demande_en_attente = models.OneToOneField(
        Etudiant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        editable=False,
    )

    matricule_en_attente = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        unique=True,
        editable=False,
    )

    class Meta:
        db_table = "demande_modification_matricule"

    def clean(self):
        if self._state.adding and not self.id_etudiant_id:
            raise ValidationError(
                "Un étudiant doit être associé à cette demande."
            )
        super().clean()

        if self.id_etudiant_id and self.nouveau_matricule:
            if self.nouveau_matricule.strip() == self.id_etudiant.matricule:
                raise ValidationError(
                    "Le nouveau matricule doit être différent du matricule actuel."
                )

        if self.id_etudiant_id and self.nouveau_matricule:
            matricule_existant = Etudiant.objects.filter(
                matricule=self.nouveau_matricule
            ).exclude(pk=self.id_etudiant_id).exists()

            if matricule_existant:
                raise ValidationError(
                    "Ce matricule est déjà utilisé par un autre étudiant."
                )

            if self.statut_demande == "EN_ATTENTE" and self.nouveau_matricule:
                demande_matricule_existante = (
                    DemandeModificationMatricule.objects.filter(
                        nouveau_matricule=self.nouveau_matricule,
                        statut_demande="EN_ATTENTE",
                    ).exclude(pk=self.pk)
                )

                if demande_matricule_existante.exists():
                    raise ValidationError(
                        "Ce matricule fait déjà l'objet d'une demande de modification."
                    )

        if self.id_etudiant_id:
            demande_existante = DemandeModificationMatricule.objects.filter(
                id_etudiant=self.id_etudiant,
                statut_demande="EN_ATTENTE",
            ).exclude(pk=self.pk)

            if (
                self.statut_demande == "EN_ATTENTE"
                and demande_existante.exists()
            ):
                raise ValidationError(
                    "Tu as déjà une demande de modification en attente."
                )

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.id_etudiant_id:
                Etudiant.objects.select_for_update().get(
                    pk=self.id_etudiant_id
             )

            self.nouveau_matricule = self.nouveau_matricule.strip()

            if self.statut_demande == "EN_ATTENTE":
                self.etudiant_avec_demande_en_attente_id = self.id_etudiant_id
                self.matricule_en_attente = self.nouveau_matricule
            else:
                self.etudiant_avec_demande_en_attente = None
                self.matricule_en_attente = None

            self.full_clean()
            super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"Demande de modification "
            f"{self.id_demande_modification} - {self.nouveau_matricule}"
        )


class VerificationMatricule(models.Model):

    DECISIONS = [
        ("ACCEPTEE", "Acceptée"),
        ("REFUSEE", "Refusée"),
    ]

    id_verification = models.BigAutoField(
        primary_key=True,
        db_column="id_verification",
    )

    date_verification = models.DateTimeField(default=timezone.now)

    decision = models.CharField(
        max_length=30,
        choices=DECISIONS,
    )

    motif = models.TextField(null=True, blank=True)

    id_demande_modification = models.ForeignKey(
        DemandeModificationMatricule,
        on_delete=models.PROTECT,
        db_column="id_demande_modification",
        related_name="verifications",
    )

    id_admin = models.ForeignKey(
        Administrateur,
        on_delete=models.PROTECT,
        db_column="id_admin",
    )

    class Meta:
        db_table = "verification_matricule"
        constraints = [
            models.UniqueConstraint(
                fields=["id_demande_modification"],
                name="une_verification_par_demande_matricule",
            ),
        ]

    def clean(self):
        super().clean()

        if self.decision == "REFUSEE" and not self.motif:
            raise ValidationError(
                "Un motif est obligatoire pour refuser la modification."
            )

    def __str__(self):
        return (
            f"Vérification {self.id_verification} - {self.decision}"
        )


class CreneauDisponibilite(models.Model):

    JOURS = [
        (1, "Lundi"),
        (2, "Mardi"),
        (3, "Mercredi"),
        (4, "Jeudi"),
        (5, "Vendredi"),
        (6, "Samedi"),
        (7, "Dimanche"),
    ]

    id_creneau = models.BigAutoField(
        primary_key=True,
        db_column="id_creneau",
    )

    jour = models.SmallIntegerField(choices=JOURS)

    heure_debut = models.TimeField()
    heure_fin = models.TimeField()

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.CASCADE,
        db_column="id_etudiant",
        related_name="creneaux_disponibilite",
    )

    class Meta:
        db_table = "creneau_disponibilite"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(jour__gte=1) & models.Q(jour__lte=7),
                name="jour_entre_1_et_7",
            ),
            models.CheckConstraint(
                condition=models.Q(heure_fin__gt=models.F("heure_debut")),
                name="heure_fin_superieure_debut",
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.id_etudiant_id
            and self.jour is not None
            and self.heure_debut
            and self.heure_fin
        ):
            chevauchement = CreneauDisponibilite.objects.filter(
                id_etudiant=self.id_etudiant,
                jour=self.jour,
                heure_debut__lt=self.heure_fin,
                heure_fin__gt=self.heure_debut,
            ).exclude(pk=self.pk)

            if chevauchement.exists():
                raise ValidationError(
                    "Ce créneau chevauche une autre disponibilité "
                    "déjà enregistrée pour ce jour."
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Créneau de {self.id_etudiant} - Jour {self.jour}"

class CentreInteret(models.Model):

    id_centre_interet = models.BigAutoField(
        primary_key=True,
        db_column="id_centre_interet",
    )

    libelle = models.CharField(
        max_length=120,
        unique=True,
    )

    description = models.TextField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "centre_interet"
        ordering = ["libelle"]

    def __str__(self):
        return self.libelle


class Competence(models.Model):

    id_competence = models.BigAutoField(
        primary_key=True,
        db_column="id_competence",
    )

    libelle = models.CharField(
        max_length=120,
        unique=True,
    )

    description = models.TextField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "competence"
        ordering = ["libelle"]

    def __str__(self):
        return self.libelle

class AvoirInteret(models.Model):
    pk = models.CompositePrimaryKey("id_etudiant", "id_centre_interet")

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.CASCADE,
        db_column="id_etudiant",
    )

    id_centre_interet = models.ForeignKey(
        CentreInteret, on_delete=models.PROTECT, db_column="id_centre_interet"
    )

    class Meta:
        db_table = "avoir_interet"

    def __str__(self):
        return f"{self.id_etudiant} - {self.id_centre_interet}"


class Maitriser(models.Model):
    NIVEAUX_MAITRISE = [
        ("DEBUTANT", "Débutant"),
        ("INTERMEDIAIRE", "Intermédiaire"),
        ("AVANCE", "Avancé"),
        ("EXPERT", "Expert"),
    ]

    pk = models.CompositePrimaryKey("id_etudiant", "id_competence")

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.CASCADE,
        db_column="id_etudiant",
    )

    id_competence = models.ForeignKey(
        Competence, on_delete=models.PROTECT, db_column="id_competence"
    )

    niveau_maitrise = models.CharField(max_length=20, choices=NIVEAUX_MAITRISE)

    class Meta:
        db_table = "maitriser"
        verbose_name = "Compétence maîtrisée"
        verbose_name_plural = "Compétences maîtrisées"

    def __str__(self):
        return f"{self.id_etudiant} - {self.id_competence}"


class Rechercher(models.Model):
    pk = models.CompositePrimaryKey("id_etudiant", "id_competence")

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.CASCADE,
        db_column="id_etudiant",
    )

    id_competence = models.ForeignKey(
        Competence, on_delete=models.PROTECT, db_column="id_competence"
    )

    class Meta:
        db_table = "rechercher"

    def __str__(self):
        return f"{self.id_etudiant} - {self.id_competence}"
