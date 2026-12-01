from django import forms
from .models import Message


class MessageForm(forms.ModelForm):

    class Meta:
        model = Message
        fields = ["contenu"]
        widgets = {
            "contenu": forms.Textarea(
                attrs={
                    "placeholder": "Écris ton message...",
                    "rows": 3,
                    "class": "form-control",
                }
            )
        }

    def clean_contenu(self):
        contenu = self.cleaned_data["contenu"].strip()

        if not contenu:
            raise forms.ValidationError("Le message ne peut pas être vide.")

        return contenu
