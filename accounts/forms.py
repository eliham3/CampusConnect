from django import forms
from django.contrib.auth.password_validation import validate_password
from PIL import Image
from django.contrib.auth.forms import AuthenticationForm

from .models import Utilisateur, Etudiant, Programme, Niveau


class InscriptionEtudiantForm(forms.Form):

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
        email = self.cleaned_data["email"].strip().lower()

        if Utilisateur.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Cette adresse email est déjà utilisée.")

        return email

    def clean_matricule(self):
        matricule = self.cleaned_data["matricule"].strip()

        if Etudiant.objects.filter(matricule=matricule).exists():
            raise forms.ValidationError("Ce matricule est déjà enregistré.")

        return matricule
    
    def clean_password(self):
        password = self.cleaned_data["password"]

        if len(password) < 8:
            raise forms.ValidationError(
                "Le mot de passe doit contenir au moins 8 caractères."
            )

        if not any(c.isupper() for c in password):
            raise forms.ValidationError(
                "Le mot de passe doit contenir au moins une majuscule."
            )

        if not any(c.islower() for c in password):
            raise forms.ValidationError(
                "Le mot de passe doit contenir au moins une minuscule."
            )

        if not any(c.isdigit() for c in password):
            raise forms.ValidationError(
                "Le mot de passe doit contenir au moins un chiffre."
            )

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
                image.verify()
                photo.seek(0)
            except Exception:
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
