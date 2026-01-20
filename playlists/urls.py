from django.urls import path
from . import views

app_name = "playlists"

urlpatterns = [
    path("", views.get_user_playlists, name="get_user_playlists"),
]