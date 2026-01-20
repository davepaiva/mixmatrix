from django.conf import settings
from django.http import JsonResponse
from django.http.request import HttpRequest
from django.shortcuts import redirect, render
import requests

from .services import (
    fetch_spotify_playlists,
    fetch_spotify_playlist_with_tracks,
)


def get_user_playlists(request: HttpRequest):
    """
    Get user's playlists from Spotify API (JSON endpoint).
    Expects an Authorization header with a Bearer token.
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        return JsonResponse({"error": "Access token not found"}, status=400)

    parts = auth_header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return JsonResponse({"error": "Invalid Authorization header format"}, status=400)

    access_token = parts[1]

    # Optional pagination parameters
    offset = request.GET.get("offset", 0)
    limit = request.GET.get("limit", None)

    try:
        offset_int = int(offset)
    except (TypeError, ValueError):
        offset_int = 0

    try:
        limit_int = int(limit) if limit is not None else None
    except (TypeError, ValueError):
        limit_int = None

    try:
        playlists, next_offset = fetch_spotify_playlists(
            access_token=access_token,
            offset=offset_int,
            limit=limit_int,
            all_pages=False,
        )
        return JsonResponse({"playlists": playlists, "next_offset": next_offset}, status=200)
    except requests.exceptions.HTTPError as e:
        return JsonResponse({"error": f"HTTP error: {e}"}, status=500)
    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Error communicating with Spotify: {e}"}, status=500)
    except Exception as e:
        return JsonResponse({"error": f"An unexpected error occurred: {e}"}, status=500)


def playlist_detail(request: HttpRequest, playlist_id: str):
    """
    Render a page showing all tracks in a given playlist, with pagination.
    """
    if not request.user.is_authenticated:  # type: ignore
        return redirect(settings.LOGIN_URL)

    # Get user's Spotify profile if it exists
    try:
        spotify_profile = request.user.spotifyprofile
    except Exception:
        spotify_profile = None

    if not spotify_profile:
        return render(
            request,
            "playlists/detail.html",
            {
                "playlist": None,
                "tracks": [],
                "page_info": {},
                "error": "We couldn't find a Spotify connection for your account.",
                "playlist_id": playlist_id,
            },
            status=400,
        )

    offset = request.GET.get("offset", 0)
    limit = request.GET.get("limit")

    try:
        offset_int = int(offset)
    except (TypeError, ValueError):
        offset_int = 0

    if limit is not None:
        try:
            limit_int = int(limit)
        except (TypeError, ValueError):
            limit_int = None
    else:
        limit_int = None

    playlist = None
    tracks = []
    page_info = {}
    error_message = None

    try:
        playlist, tracks, page_info = fetch_spotify_playlist_with_tracks(
            access_token=spotify_profile.access_token,
            playlist_id=playlist_id,
            offset=offset_int,
            limit=limit_int,
        )
    except requests.exceptions.HTTPError as e:
        error_message = f"Error loading playlist from Spotify: {e}"
    except requests.exceptions.RequestException as e:
        error_message = f"Network error while talking to Spotify: {e}"
    except Exception as e:
        error_message = f"An unexpected error occurred: {e}"

    context = {
        "playlist": playlist,
        "tracks": tracks,
        "page_info": page_info,
        "error": error_message,
        "playlist_id": playlist_id,
    }
    return render(request, "playlists/detail.html", context)