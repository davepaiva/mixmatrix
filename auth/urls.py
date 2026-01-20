from django.urls import path
from . import views

app_name = "auth"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("spotify/", views.spotify_authorize, name="spotify_authorize"),
    path("callback/", views.spotify_callback, name="spotify_callback"),
    path("logout/", views.logout_view, name="logout"),
]