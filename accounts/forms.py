from django.core.exceptions import ValidationError
import os
from django import forms
from django.contrib.auth.password_validation import validate_password
from PIL import Image
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm, UserChangeForm
from django.forms import inlineformset_factory

from .models import (
    Utilisateur,
    Etudiant,
    Programme,
    Niveau,
    DemandeInscription,
    CentreInteret,
    Competence,
    CreneauDisponibilite,
    AvoirInteret,
    Maitriser,
    Rechercher,
    DemandeModificationMatricule,
)

class InscriptionEtudiantForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.etudiant_existant = None

    # Informations du compte
    email = forms.EmailField(label="Adresse email", max_length=254)

    password = forms.CharField(
        label="Mot de passe", widget=forms.PasswordInput, validators=[validate_password]
    )

    confirmation_password = forms.CharField(
        label="Confirmer le mot de passe", widget=forms.PasswordInput
    )

    # Informations personnelles
    nom = forms.CharField(label="Nom", max_length=100)

    prenom = forms.CharField(label="Prénom", max_length=150)

    matricule = forms.CharField(label="Matricule universitaire", max_length=50)

    photo_carte_etudiant = forms.FileField(label="Photo de la carte étudiante")

    # Informations universitaires
    programme = forms.ModelChoiceField(
        label="Programme d'études", queryset=Programme.objects.all()
    )

    niveau = forms.ModelChoiceField(
        label="Niveau d'études", queryset=Niveau.objects.all()
    )

    # Acceptation des conditions
    acceptation_cgu = forms.BooleanField(
        label="J'accepte les Conditions Générales d'Utilisation"
    )

    acceptation_confidentialite = forms.BooleanField(
        label="J'accepte la Politique de confidentialité"
    )

    acceptation_informations = forms.BooleanField(
        label="Je confirme que les informations fournies sont exactes."
    )

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()


    def clean_matricule(self):
        return self.cleaned_data["matricule"].strip()
    
    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password)
        return password

    def clean_photo_carte_etudiant(self):
        photo = self.cleaned_data["photo_carte_etudiant"]

        extensions_autorisees = [".jpg", ".jpeg", ".png"]

        import os

        extension = os.path.splitext(photo.name)[1].lower()

        if extension not in extensions_autorisees:
            raise forms.ValidationError("Veuillez sélectionner une image JPG ou PNG.")

        if photo.size > 5 * 1024 * 1024:
            raise forms.ValidationError("L'image ne doit pas dépasser 5 Mo.")

        return photo

    def clean(self):
        cleaned_data = super().clean()

        photo = cleaned_data.get("photo_carte_etudiant")

        if photo:
            try:
                image = Image.open(photo)

                if image.format not in ["JPEG", "PNG"]:
                    self.add_error(
                        "photo_carte_etudiant",
                        "Seules les images JPG, JPEG et PNG sont autorisées.",
                    )
                else:
                    image.verify()
                    photo.seek(0)

            except (Image.UnidentifiedImageError, OSError):
                self.add_error(
                    "photo_carte_etudiant",
                    "Le fichier sélectionné n'est pas une image valide.",
                )

        password = cleaned_data.get("password")
        confirmation = cleaned_data.get("confirmation_password")

        if password and confirmation and password != confirmation:
            self.add_error(
                "confirmation_password", "Les deux mots de passe ne correspondent pas."
            )

        email = cleaned_data.get("email")
        matricule = cleaned_data.get("matricule")

        if email and matricule:

            utilisateur_existant = Utilisateur.objects.filter(
                email__iexact=email
            ).first()

            etudiant_par_matricule = Etudiant.objects.filter(
                matricule=matricule
            ).first()

            if utilisateur_existant or etudiant_par_matricule:

                if not utilisateur_existant or not etudiant_par_matricule:
                    self.add_error(
                        "email",
                        "Cette adresse e-mail ou ce matricule est déjà associé à un compte.",
                    )

                else:
                    etudiant = Etudiant.objects.filter(
                        id_utilisateur=utilisateur_existant
                    ).first()

                    if (
                        etudiant is None
                        or etudiant.pk != etudiant_par_matricule.pk
                    ):
                        self.add_error(
                            "matricule",
                            "L'adresse e-mail et le matricule ne correspondent pas au même étudiant.",
                        )

                    else:
                        derniere_demande = DemandeInscription.objects.filter(
                            id_etudiant=etudiant
                        ).order_by("-date_demande").first()

                        if (
                            derniere_demande is None
                            or derniere_demande.statut_demande != "REFUSEE"
                            or etudiant.statut_compte != "EN_ATTENTE"
                            or utilisateur_existant.is_active
                        ):
                            self.add_error(
                                "email",
                                "Ce compte ne peut pas effectuer une nouvelle inscription.",
                            )
                        else:
                            self.etudiant_existant = etudiant

        return cleaned_data


class ConnexionForm(AuthenticationForm):

    username = forms.EmailField(
        label="Adresse email",
        widget=forms.EmailInput(
            attrs={"placeholder": "Votre adresse email", "autofocus": True}
        ),
    )

    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={"placeholder": "Votre mot de passe"}),
    )


class ProfilEtudiantForm(forms.Form):

    nom = forms.CharField(
        label="Nom",
        max_length=100,
    )

    prenom = forms.CharField(
        label="Prénom",
        max_length=150,
    )

    photo_profil = forms.ImageField(
        label="Photo de profil",
        required=False,
    )

    afficher_photo_profil = forms.BooleanField(
        label="Afficher ma photo de profil",
        required=False,
    )

    afficher_centres_interet = forms.BooleanField(
        label="Afficher mes centres d'intérêt",
        required=False,
    )

    afficher_disponibilites = forms.BooleanField(
        label="Afficher mes disponibilités",
        required=False,
    )

    afficher_competences_recherchees = forms.BooleanField(
        label="Afficher les compétences que je recherche",
        required=False,
    )

    def __init__(self, *args, etudiant=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.etudiant = etudiant

        if etudiant:
            for champ in [
                "nom",
                "prenom",
                "afficher_photo_profil",
                "afficher_centres_interet",
                "afficher_disponibilites",
                "afficher_competences_recherchees",
            ]:
                self.fields[champ].initial = getattr(etudiant, champ)

    def clean_photo_profil(self):
        photo = self.cleaned_data.get("photo_profil")

        if not photo:
            return photo

        if photo.size > 5 * 1024 * 1024:
            raise forms.ValidationError(
                "La photo de profil ne doit pas dépasser 5 Mo."
            )

        try:
            image = Image.open(photo)

            if image.format not in ["JPEG", "PNG"]:
                raise forms.ValidationError(
                    "Seules les images JPG, JPEG et PNG sont autorisées."
                )

            image.verify()
            photo.seek(0)

        except (Image.UnidentifiedImageError, OSError):
            raise forms.ValidationError(
                "Le fichier envoyé n'est pas une image valide."
            )

        return photo


class CompetencesEtudiantForm(forms.Form):

    competences = forms.ModelMultipleChoiceField(
        label="Mes compétences",
        queryset=Competence.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    NIVEAUX = Maitriser.NIVEAUX_MAITRISE

    def __init__(self, *args, etudiant=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.etudiant = etudiant

        niveaux_existants = {}

        if etudiant:
            relations = Maitriser.objects.filter(
                id_etudiant=etudiant
            ).select_related("id_competence")

            niveaux_existants = {
                relation.id_competence_id: relation.niveau_maitrise
                for relation in relations
            }

            self.initial["competences"] = list(niveaux_existants.keys())

        for competence in Competence.objects.all():
            self.fields[f"niveau_{competence.pk}"] = forms.ChoiceField(
                label=f"Niveau : {competence.libelle}",
                choices=[("", "Choisir un niveau")] + list(self.NIVEAUX),
                required=False,
                initial=niveaux_existants.get(competence.pk, ""),
            )

    def clean(self):
        cleaned_data = super().clean()
        competences = cleaned_data.get("competences", [])

        for competence in competences:
            niveau = cleaned_data.get(f"niveau_{competence.pk}")

            if not niveau:
                self.add_error(
                    f"niveau_{competence.pk}",
                    "Veuillez choisir un niveau de maîtrise.",
                )

        return cleaned_data

class CompetencesRechercheesForm(forms.Form):

    competences_recherchees = forms.ModelMultipleChoiceField(
        label="Compétences que je souhaite acquérir",
        queryset=Competence.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, etudiant=None, **kwargs):
        super().__init__(*args, **kwargs)

        if etudiant:
            self.initial["competences_recherchees"] = (
                Rechercher.objects.filter(
                    id_etudiant=etudiant
                ).values_list("id_competence_id", flat=True)
            )

class CentresInteretForm(forms.Form):

    centres_interet = forms.ModelMultipleChoiceField(
        label="Mes centres d'intérêt",
        queryset=CentreInteret.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, etudiant=None, **kwargs):
        super().__init__(*args, **kwargs)

        if etudiant:
            self.initial["centres_interet"] = (
                AvoirInteret.objects.filter(
                    id_etudiant=etudiant
                ).values_list("id_centre_interet_id", flat=True)
            )

class CreneauDisponibiliteForm(forms.ModelForm):

    JOURS = [
        (1, "Lundi"),
        (2, "Mardi"),
        (3, "Mercredi"),
        (4, "Jeudi"),
        (5, "Vendredi"),
        (6, "Samedi"),
        (7, "Dimanche"),
    ]

    jour = forms.TypedChoiceField(
        label="Jour",
        choices=JOURS,
        coerce=int,
    )

    class Meta:
        model = CreneauDisponibilite
        fields = ["jour", "heure_debut", "heure_fin"]
        widgets = {
            "heure_debut": forms.TimeInput(attrs={"type": "time"}),
            "heure_fin": forms.TimeInput(attrs={"type": "time"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        debut = cleaned_data.get("heure_debut")
        fin = cleaned_data.get("heure_fin")

        if debut and fin and fin <= debut:
            raise forms.ValidationError(
                "L'heure de fin doit être postérieure à l'heure de début."
            )

        return cleaned_data


CreneauxDisponibiliteFormSet = inlineformset_factory(
    Etudiant,
    CreneauDisponibilite,
    form=CreneauDisponibiliteForm,
    fields=["jour", "heure_debut", "heure_fin"],
    extra=1,
    can_delete=True,
)

class DemandeSuppressionCompteForm(forms.Form):

    confirmation = forms.BooleanField(
        label="Je confirme vouloir demander la suppression définitive de mon compte après le délai de 30 jours.",
        required=True,
        error_messages={
            "required": "Vous devez confirmer votre demande de suppression."
        },
    )

class DesactivationCompteForm(forms.Form):

    confirmation = forms.BooleanField(
        label="Je confirme vouloir désactiver temporairement mon compte.",
        required=True,
        error_messages={
            "required": "Vous devez confirmer la désactivation de votre compte."
        },
    )

class DemandeModificationMatriculeForm(forms.Form):

    nouveau_matricule = forms.CharField(
        label="Nouveau matricule",
        max_length=50,
    )

    photo_nouvelle_carte = forms.FileField(
        label="Photo de la nouvelle carte étudiante"
    )

    def __init__(self, *args, etudiant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.etudiant = etudiant

    def clean_nouveau_matricule(self):
        matricule = self.cleaned_data["nouveau_matricule"].strip()

        if self.etudiant and matricule == self.etudiant.matricule:
            raise forms.ValidationError(
                "Ce matricule est déjà celui de votre compte."
            )

        if Etudiant.objects.filter(matricule=matricule).exists():
            raise forms.ValidationError(
                "Ce matricule est déjà utilisé par un autre étudiant."
            )

        return matricule

    def clean_photo_nouvelle_carte(self):
        photo = self.cleaned_data["photo_nouvelle_carte"]

        extensions_autorisees = [".jpg", ".jpeg", ".png"]
        extension = os.path.splitext(photo.name)[1].lower()

        if extension not in extensions_autorisees:
            raise forms.ValidationError(
                "Seules les images JPG, JPEG et PNG sont autorisées."
            )

        if photo.size > 5 * 1024 * 1024:
            raise forms.ValidationError(
                "L'image ne doit pas dépasser 5 Mo."
            )

        try:
            image = Image.open(photo)

            if image.format not in ["JPEG", "PNG"]:
                raise forms.ValidationError(
                    "Le fichier doit être une image JPG ou PNG."
                )

            image.verify()
            photo.seek(0)

        except (Image.UnidentifiedImageError, OSError):
            raise forms.ValidationError(
                "Le fichier sélectionné n'est pas une image valide."
            )

        return photo

class UtilisateurCreationForm(UserCreationForm):
    class Meta:
        model = Utilisateur
        fields = ("email", "type_compte")


class UtilisateurChangeForm(UserChangeForm):
    class Meta:
        model = Utilisateur
        fields = (
            "email",
            "type_compte",
            "is_active",
            "is_staff",
            "is_superuser",
            "groups",
            "user_permissions",
        )