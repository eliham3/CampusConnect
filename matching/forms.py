from django import forms

from accounts.models import Competence, Maitriser
from matching.models import PropositionCompetence, CategorieCompetence


class MaitriserForm(forms.ModelForm):

    class Meta:
        model = Maitriser
        fields = [
            "id_competence",
            "niveau_maitrise",
        ]

        labels = {
            "id_competence": "Compétence",
            "niveau_maitrise": "Niveau de maîtrise",
        }

        widgets = {
            "id_competence": forms.Select(attrs={"class": "form-control"}),
            "niveau_maitrise": forms.Select(attrs={"class": "form-control"}),
        }


class ModifierMaitriseForm(forms.ModelForm):

    class Meta:
        model = Maitriser
        fields = ["niveau_maitrise"]

        labels = {
            "niveau_maitrise": "Nouveau niveau de maîtrise",
        }

        widgets = {
            "niveau_maitrise": forms.Select(attrs={"class": "form-control"}),
        }


class PropositionCompetenceForm(forms.ModelForm):

    class Meta:
        model = PropositionCompetence
        fields = [
            "libelle_propose",
            "description",
        ]

        labels = {
            "libelle_propose": "Nom de la compétence",
            "description": "Description de la compétence",
        }

        widgets = {
            "libelle_propose": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Exemple : Développement avec Flutter",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Décrivez brièvement cette compétence...",
                }
            ),
        }


class TraiterPropositionCompetenceForm(forms.Form):

    categorie = forms.ModelChoiceField(
        queryset=CategorieCompetence.objects.all(),
        label="Catégorie de la compétence",
        empty_label="Choisir une catégorie",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
