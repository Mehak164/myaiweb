from django.urls import path
from . import views

urlpatterns = [
    path("", views.login_view, name="login"),       # optional: root -> login
    path("signup/", views.signup_view, name="signup"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("export/", views.export_chat, name="export_chat"),
    path("delete_chat/<int:conversation_id>/", views.delete_chat, name="delete_chat"),
    path("ask/", views.ask_gpt, name="ask_gpt"),
    path("new_chat/", views.new_chat, name="new_chat"),
]