from django import forms

from accounts.models import Competence
from .models import Projet, Candidature, Participer


class ProjetForm(forms.ModelForm):

    competences_recherchees = forms.ModelMultipleChoiceField(
        queryset=Competence.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Compétences recherchées",
    )

    class Meta:
        model = Projet
        fields = [
            "titre",
            "description",
            "categorie",
            "objectifs",
            "taille_equipe_max",
            "modalite",
        ]

        labels = {
            "titre": "Titre du projet",
            "description": "Description du projet",
            "categorie": "Catégorie",
            "objectifs": "Objectifs du projet",
            "taille_equipe_max": "Nombre maximal de membres",
            "modalite": "Modalité de collaboration",
        }

        widgets = {
            "titre": forms.TextInput(
                attrs={"placeholder": "Ex. : Création d'une application web"}
            ),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Décrivez votre projet..."}
            ),
            "categorie": forms.TextInput(
                attrs={"placeholder": "Ex. : Informatique, Environnement..."}
            ),
            "objectifs": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Quels sont les objectifs du projet ?"}
            ),
            "taille_equipe_max": forms.NumberInput(attrs={"min": 1}),
        }


class CandidatureForm(forms.ModelForm):

    class Meta:
        model = Candidature
        fields = ["motivation"]

        labels = {
            "motivation": "Pourquoi souhaitez-vous rejoindre ce projet ?",
        }

        widgets = {
            "motivation": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Présentez votre motivation et ce que vous pouvez apporter au projet...",
                }
            ),
        }


class TransfertResponsabiliteForm(forms.Form):
    successeur = forms.ModelChoiceField(
        queryset=Participer.objects.none(),
        label="Choisir le nouveau responsable",
        empty_label="Sélectionnez un membre",
    )

    def __init__(self, *args, equipe=None, **kwargs):
        super().__init__(*args, **kwargs)

        if equipe:
            self.fields["successeur"].queryset = Participer.objects.filter(
                id_equipe=equipe,
                statut_participation="ACTIF",
                role_membre="MEMBRE",
            ).select_related("id_etudiant")


class ChangerStatutProjetForm(forms.Form):
    statut = forms.ChoiceField(
        choices=Projet.STATUTS,
        label="Nouveau statut du projet",
    )
