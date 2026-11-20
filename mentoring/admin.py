from django.contrib import admin
from .models import (
    ProfilAccompagnement,
    DemandeAccompagnement,
    Accompagnement,
    Concerner,
)

admin.site.register(ProfilAccompagnement)
admin.site.register(DemandeAccompagnement)
admin.site.register(Accompagnement)
admin.site.register(Concerner)