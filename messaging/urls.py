from django.urls import path
from . import views

app_name = "messaging"

urlpatterns = [
    path("", views.mes_conversations, name="mes_conversations"),
    path(
        "<int:id_conversation>/",
        views.ouvrir_conversation,
        name="ouvrir_conversation",
    ),
    path(
        "message/<int:id_message>/signaler/",
        views.signaler_message,
        name="signaler_message",
    ),
    path(
        "conversation/<int:id_conversation>/signaler/",
        views.signaler_conversation,
        name="signaler_conversation",
    ),
]
