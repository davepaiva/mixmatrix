from django.shortcuts import render, redirect
from django.http import HttpRequest
from django.conf import settings

from playlists.services import fetch_spotify_playlists


def dashboard_view(request: HttpRequest):
    """
    Dashboard page view - shows user info and playlists after successful login
    """
    if not request.user.is_authenticated:  # type: ignore
        return redirect(settings.LOGIN_URL)

    # Get user's Spotify profile if it exists
    try:
        spotify_profile = request.user.spotifyprofile
    except Exception:
        spotify_profile = None

    playlists = []
    playlists_error = None

    if spotify_profile:
        try:
            playlists, _ = fetch_spotify_playlists(
                access_token=spotify_profile.access_token,
                all_pages=True,
            )
        except Exception:
            playlists_error = (
                "We couldn't load your playlists from Spotify right now. "
                "Please try again later."
            )

    context = {
        "user": request.user,
        "spotify_profile": spotify_profile,
        "playlists": playlists,
        "playlists_error": playlists_error,
    }
    return render(request, "dashboard/root.html", context)

