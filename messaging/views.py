from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from .models import Conversation, ParticipationConversation, Message
from core.models import Notification
from .forms import MessageForm


@login_required
def mes_conversations(request):
    etudiant = request.user.etudiant

    participations = ParticipationConversation.objects.filter(
        id_etudiant=etudiant,
        statut_participation="ACTIF",
    ).select_related("id_conversation")

    conversations = [participation.id_conversation for participation in participations]

    return render(
        request,
        "messaging/mes_conversations.html",
        {"conversations": conversations},
    )


@login_required
def ouvrir_conversation(request, id_conversation):

    etudiant = request.user.etudiant

    conversation = get_object_or_404(
        Conversation,
        id_conversation=id_conversation,
    )

    participation = ParticipationConversation.objects.filter(
        id_conversation=conversation,
        id_etudiant=etudiant,
        statut_participation="ACTIF",
    ).first()

    if participation is None:
        return render(
            request,
            "messaging/acces_refuse.html",
            status=403,
        )

    if request.method == "POST":
        form = MessageForm(request.POST)

        if form.is_valid():
            message = form.save(commit=False)
            message.id_conversation = conversation
            message.id_etudiant = etudiant
            message.date_envoi = timezone.now()
            message.statut_message = "ENVOYE"
            message.save()

            # Récupérer les autres participants actifs
            participants = ParticipationConversation.objects.filter(
                id_conversation=conversation,
                statut_participation="ACTIF",
            ).exclude(id_etudiant=etudiant)

            # Créer une notification pour chaque destinataire
            for participant in participants:
                Notification.objects.create(
                    type_notification="NOUVEAU_MESSAGE",
                    contenu=f"Nouveau message de {etudiant} dans une conversation.",
                    date_creation=timezone.now(),
                    id_etudiant=participant.id_etudiant,
                )

            return redirect(
                "messaging:ouvrir_conversation",
                id_conversation=conversation.id_conversation,
            )

    else:
        form = MessageForm()

    # Marquer les messages reçus comme lus
    Message.objects.filter(
        id_conversation=conversation,
        statut_message="ENVOYE",
    ).exclude(id_etudiant=etudiant).update(statut_message="LU")

    # Récupérer les messages de la conversation
    messages_conversation = (
        Message.objects.filter(id_conversation=conversation)
        .select_related("id_etudiant")
        .order_by("date_envoi")
    )

    return render(
        request,
        "messaging/conversation.html",
        {
            "conversation": conversation,
            "messages_conversation": messages_conversation,
            "form": form,
        },
    )


@login_required
def signaler_message(request, id_message):
    etudiant = request.user.etudiant

    message = get_object_or_404(
        Message.objects.select_related("id_conversation"),
        id_message=id_message,
    )

    # Vérifier que l'étudiant participe activement à la conversation
    participation = ParticipationConversation.objects.filter(
        id_conversation=message.id_conversation,
        id_etudiant=etudiant,
        statut_participation="ACTIF",
    ).first()

    if participation is None:
        return render(
            request,
            "messaging/acces_refuse.html",
            status=403,
        )

    # Un étudiant ne peut pas signaler son propre message
    if message.id_etudiant == etudiant:
        return redirect(
            "messaging:ouvrir_conversation",
            id_conversation=message.id_conversation.id_conversation,
        )

    if request.method == "POST":
        from core.models import Signalement

        motif = request.POST.get("motif", "").strip()
        description = request.POST.get("description", "").strip()

        if motif and description:
            Signalement.objects.create(
                motif=motif,
                description=description,
                date_signalement=timezone.now(),
                statut_traitement="EN_ATTENTE",
                id_etudiant_auteur=etudiant,
                id_message_cible=message,
            )

            return redirect(
                "messaging:ouvrir_conversation",
                id_conversation=message.id_conversation.id_conversation,
            )

    return render(
        request,
        "messaging/signaler_message.html",
        {"message": message},
    )


@login_required
def signaler_conversation(request, id_conversation):
    etudiant = request.user.etudiant

    conversation = get_object_or_404(
        Conversation,
        id_conversation=id_conversation,
    )

    # Vérifier que l'étudiant participe activement à la conversation
    participation = ParticipationConversation.objects.filter(
        id_conversation=conversation,
        id_etudiant=etudiant,
        statut_participation="ACTIF",
    ).first()

    if participation is None:
        return render(
            request,
            "messaging/acces_refuse.html",
            status=403,
        )

    if request.method == "POST":
        from core.models import Signalement

        motif = request.POST.get("motif", "").strip()
        description = request.POST.get("description", "").strip()

        if motif and description:
            Signalement.objects.create(
                motif=motif,
                description=description,
                date_signalement=timezone.now(),
                statut_traitement="EN_ATTENTE",
                id_etudiant_auteur=etudiant,
                id_conversation=conversation,
            )

            return redirect(
                "messaging:ouvrir_conversation",
                id_conversation=conversation.id_conversation,
            )

    return render(
        request,
        "messaging/signaler_conversation.html",
        {"conversation": conversation},
    )
