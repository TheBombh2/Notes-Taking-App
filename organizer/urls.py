from django.urls import path

from organizer import views

app_name = "organizer"

urlpatterns = [
    path("", views.today, name="today"),
    path("inbox/", views.inbox, name="inbox"),
    path("lists/", views.lists, name="lists"),
    path("lists/<int:pk>/", views.list_detail, name="list-detail"),
    path("items/", views.capture, name="capture"),
    path("items/<int:pk>/edit/", views.edit_entry, name="edit"),
    path("items/<int:pk>/delete/", views.delete_entry, name="delete"),
    path("items/<int:pk>/complete/", views.complete_task, name="complete"),
    path("chat/", views.chat, name="chat"),
    path("chat/turn/", views.chat_turn, name="chat-turn"),
    path("chat/clear/", views.clear_chat, name="chat-clear"),
    path("chat/actions/<uuid:action_id>/select/", views.chat_action_select, name="chat-action-select"),
    path("chat/actions/<uuid:action_id>/confirm/", views.chat_action_confirm, name="chat-action-confirm"),
    path("chat/actions/<uuid:action_id>/cancel/", views.chat_action_cancel, name="chat-action-cancel"),
    path("settings/notifications/", views.notification_settings, name="notification-settings"),
    path("api/push-subscriptions/", views.register_subscription, name="push-subscription"),
    path("service-worker.js", views.service_worker, name="service-worker"),
]
