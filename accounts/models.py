
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager


class UtilisateurManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("L'adresse email est obligatoire.")

        email = self.normalize_email(email)

        utilisateur = self.model(
            email=email,
            **extra_fields
        )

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

        return self.create_user(email, password, **extra_fields)


class Utilisateur(AbstractBaseUser, PermissionsMixin):

    TYPE_COMPTE = [
        ("ETUDIANT", "Étudiant"),
        ("ADMINISTRATEUR", "Administrateur"),
    ]

    id_utilisateur = models.BigAutoField(
    primary_key=True,
    db_column="id_utilisateur",
    serialize=False
    )
    email = models.EmailField(
        max_length=254,
        unique=True
    )

    password = models.CharField(
        max_length=255,
        db_column="mot_de_passe"
    )

    type_compte = models.CharField(
    max_length=20,
    choices=TYPE_COMPTE
    )
    # Champs techniques nécessaires au fonctionnement de Django
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    objects = UtilisateurManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "utilisateur"

    def __str__(self):
        return self.email
    
class Programme(models.Model):

    id_programme = models.BigAutoField(
        primary_key=True,
        db_column="id_programme"
    )

    libelle_programme = models.CharField(
        max_length=150
    )

    description = models.TextField(
        null=True,
        blank=True
    )

    class Meta:
        db_table = "programme"

    def __str__(self):
        return self.libelle_programme

class Niveau(models.Model):

    id_niveau = models.BigAutoField(
        primary_key=True,
        db_column="id_niveau"
    )

    libelle_niveau = models.CharField(
        max_length=50
    )

    class Meta:
        db_table = "niveau"

    def __str__(self):
        return self.libelle_niveau

class Etudiant(models.Model):

    id_etudiant = models.BigAutoField(
        primary_key=True,
        db_column="id_etudiant"
    )

    nom = models.CharField(max_length=100)

    prenom = models.CharField(max_length=150)

    matricule = models.CharField(
        max_length=50,
        unique=True
    )

    photo_profil = models.CharField(
        max_length=500,
        null=True,
        blank=True
    )

    statut_compte = models.CharField(max_length=30)

    date_inscription = models.DateTimeField()

    id_programme = models.ForeignKey(
        Programme,
        on_delete=models.PROTECT,
        db_column="id_programme"
    )

    id_niveau = models.ForeignKey(
        Niveau,
        on_delete=models.PROTECT,
        db_column="id_niveau"
    )

    id_utilisateur = models.OneToOneField(
        Utilisateur,
        on_delete=models.PROTECT,
        db_column="id_utilisateur"
    )

    class Meta:
        db_table = "etudiant"

    def __str__(self):
        return f"{self.prenom} {self.nom}"

class Administrateur(models.Model):

    id_admin = models.BigAutoField(
        primary_key=True,
        db_column="id_admin"
    )

    nom = models.CharField(max_length=100)

    prenom = models.CharField(max_length=150)

    id_utilisateur = models.OneToOneField(
        Utilisateur,
        on_delete=models.PROTECT,
        db_column="id_utilisateur"
    )

    class Meta:
        db_table = "administrateur"

    def __str__(self):
        return f"{self.prenom} {self.nom}"

class DemandeInscription(models.Model):
    id_demande = models.BigAutoField(
        primary_key=True,
        db_column="id_demande"
    )
    photo_carte_etudiant = models.CharField(max_length=500)
    date_demande = models.DateTimeField()
    statut_demande = models.CharField(max_length=30, verbose_name="Statut de la demande")
    date_decision = models.DateTimeField(null=True, blank=True)
    motif_rejet = models.TextField(null=True, blank=True)

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.PROTECT,
        db_column="id_etudiant"
    )

    class Meta:
        db_table = "demande_inscription"

    def __str__(self):
        return f"Demande {self.id_demande} - {self.id_etudiant}"

class Examen(models.Model):
    id_examen = models.BigAutoField(
        primary_key=True,
        db_column="id_examen"
    )
    date_examen = models.DateTimeField()
    decision = models.CharField(max_length=30)
    motif = models.TextField(null=True, blank=True)

    id_demande = models.ForeignKey(
        DemandeInscription,
        on_delete=models.PROTECT,
        db_column="id_demande"
    )

    id_admin = models.ForeignKey(
        Administrateur,
        on_delete=models.PROTECT,
        db_column="id_admin"
    )

    class Meta:
        db_table = "examen"

    def __str__(self):
        return f"Examen {self.id_examen} - {self.decision}"

class DemandeModificationMatricule(models.Model):
    id_demande_modification = models.BigAutoField(
        primary_key=True,
        db_column="id_demande_modification"
    )
    nouveau_matricule = models.CharField(max_length=50)
    photo_nouvelle_carte = models.CharField(max_length=500)
    date_demande = models.DateTimeField()
    statut_demande = models.CharField(max_length=30)

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.PROTECT,
        db_column="id_etudiant"
    )

    class Meta:
        db_table = "demande_modification_matricule"

    def __str__(self):
        return f"Demande de modification {self.id_demande_modification} - {self.nouveau_matricule}"

class VerificationMatricule(models.Model):
    id_verification = models.BigAutoField(
        primary_key=True,
        db_column="id_verification"
    )
    date_verification = models.DateTimeField()
    decision = models.CharField(max_length=30)
    motif = models.TextField(null=True, blank=True)

    id_demande_modification = models.ForeignKey(
        DemandeModificationMatricule,
        on_delete=models.PROTECT,
        db_column="id_demande_modification"
    )

    id_admin = models.ForeignKey(
        Administrateur,
        on_delete=models.PROTECT,
        db_column="id_admin"
    )

    class Meta:
        db_table = "verification_matricule"

    def __str__(self):
        return f"Vérification {self.id_verification} - {self.decision}"


class CreneauDisponibilite(models.Model):
    id_creneau = models.BigAutoField(
        primary_key=True,
        db_column="id_creneau"
    )

    jour = models.SmallIntegerField()

    heure_debut = models.TimeField()
    heure_fin = models.TimeField()

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.PROTECT,
        db_column="id_etudiant"
    )

    class Meta:
        db_table = "creneau_disponibilite"

        constraints = [
            models.CheckConstraint(
                condition=models.Q(jour__gte=1) & models.Q(jour__lte=7),
                name="jour_entre_1_et_7"
            ),
            models.CheckConstraint(
                condition=models.Q(heure_fin__gt=models.F("heure_debut")),
                name="heure_fin_superieure_debut"
            )
        ]

    def __str__(self):
        return f"Créneau de {self.id_etudiant} - Jour {self.jour}"
    
class CentreInteret(models.Model):
    id_centre_interet = models.BigAutoField(
        primary_key=True,
        db_column="id_centre_interet"
    )

    libelle = models.CharField(max_length=120)

    description = models.TextField(
        null=True,
        blank=True
    )

    class Meta:
        db_table = "centre_interet"

    def __str__(self):
        return self.libelle
    

class Competence(models.Model):
    id_competence = models.BigAutoField(
        primary_key=True,
        db_column="id_competence"
    )
    libelle = models.CharField(max_length=120)
    description = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "competence"

    def __str__(self):
        return self.libelle


class AvoirInteret(models.Model):
    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.PROTECT,
        db_column="id_etudiant"
    )
    id_centre_interet = models.ForeignKey(
        CentreInteret,
        on_delete=models.PROTECT,
        db_column="id_centre_interet"
    )

    class Meta:
        db_table = "avoir_interet"
        constraints = [
            models.UniqueConstraint(
                fields=["id_etudiant", "id_centre_interet"],
                name="unique_etudiant_centre_interet"
            )
        ]

    def __str__(self):
        return f"{self.id_etudiant} - {self.id_centre_interet}"


class Maitriser(models.Model):
    NIVEAUX_MAITRISE = [
        ("DEBUTANT", "Débutant"),
        ("INTERMEDIAIRE", "Intermédiaire"),
        ("AVANCE", "Avancé"),
        ("EXPERT", "Expert"),
    ]

    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.PROTECT,
        db_column="id_etudiant"
    )
    id_competence = models.ForeignKey(
        Competence,
        on_delete=models.PROTECT,
        db_column="id_competence"
    )
    niveau_maitrise = models.CharField(
        max_length=20,
        choices=NIVEAUX_MAITRISE
    )

    class Meta:
        db_table = "maitriser"
        constraints = [
            models.UniqueConstraint(
                fields=["id_etudiant", "id_competence"],
                name="unique_etudiant_competence_maitrisee"
            )
        ]

    def __str__(self):
        return f"{self.id_etudiant} - {self.id_competence}"


class Rechercher(models.Model):
    id_etudiant = models.ForeignKey(
        Etudiant,
        on_delete=models.PROTECT,
        db_column="id_etudiant"
    )
    id_competence = models.ForeignKey(
        Competence,
        on_delete=models.PROTECT,
        db_column="id_competence"
    )

    class Meta:
        db_table = "rechercher"
        constraints = [
            models.UniqueConstraint(
                fields=["id_etudiant", "id_competence"],
                name="unique_etudiant_competence_recherchee"
            )
        ]

    def __str__(self):
        return f"{self.id_etudiant} - {self.id_competence}"

