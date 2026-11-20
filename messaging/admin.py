from django.contrib import admin
from .models import (
    Conversation,
    ParticipationConversation,
    Message,
)

admin.site.register(Conversation)
admin.site.register(ParticipationConversation)
admin.site.register(Message)