from django.contrib import admin
from .models import Equipe, Projet, Candidature, TransfertResponsabilite

admin.site.register(Equipe)
admin.site.register(Projet)
admin.site.register(Candidature)
admin.site.register(TransfertResponsabilite)
