from django import forms
from .models import ProfilAccompagnement, DemandeAccompagnement
from accounts.models import Competence


class ProfilAccompagnementForm(forms.ModelForm):

    class Meta:
        model = ProfilAccompagnement
        fields = [
            "type_accompagnement",
            "presentation",
            "capacite_max",
        ]

        labels = {
            "type_accompagnement": "Type d'accompagnement",
            "presentation": "Présentation",
            "capacite_max": "Nombre maximal d'étudiants",
        }

        widgets = {
            "presentation": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Présente les matières ou compétences que tu peux enseigner...",
                }
            ),
            "capacite_max": forms.NumberInput(
                attrs={
                    "min": 1,
                    "placeholder": "Exemple : 5",
                }
            ),
        }


class RechercheAccompagnateurForm(forms.Form):
    type_accompagnement = forms.ChoiceField(
        choices=[("", "Tous les types")] + ProfilAccompagnement.TYPES,
        required=False,
        label="Type d'accompagnement",
    )

    competence = forms.ModelChoiceField(
        queryset=Competence.objects.all().order_by("libelle"),
        required=False,
        empty_label="Toutes les compétences",
        label="Compétence recherchée",
    )


class DemandeAccompagnementForm(forms.ModelForm):
    competences = forms.ModelMultipleChoiceField(
        queryset=Competence.objects.all().order_by("libelle"),
        required=True,
        label="Compétences concernées",
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = DemandeAccompagnement
        fields = ["objectifs"]
        labels = {
            "objectifs": "Quels sont tes objectifs ?",
        }
        widgets = {
            "objectifs": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Décris ce que tu souhaites apprendre ou améliorer...",
                }
            ),
        }


class ReponseDemandeForm(forms.Form):
    modalite = forms.ChoiceField(
        choices=[
            ("PRESENTIEL", "Présentiel"),
            ("DISTANCIEL", "Distanciel"),
            ("HYBRIDE", "Hybride"),
        ],
        label="Modalité de l'accompagnement",
        widget=forms.RadioSelect,
    )
