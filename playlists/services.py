from urllib.parse import urlparse, parse_qs
from typing import Any, Dict, List, Optional, Tuple

from django.conf import settings
import requests


def fetch_spotify_playlists(
    access_token: str,
    offset: int = 0,
    limit: Optional[int] = None,
    all_pages: bool = False,
) -> Tuple[List[dict], Optional[int]]:
    """
    Fetch the current user's playlists from Spotify.

    Returns a tuple of (playlists, next_offset).
    - playlists: list of playlist objects from Spotify.
    - next_offset: the offset for the next page, or None if there is no next page.
    """
    if not access_token:
        raise ValueError("access_token is required to fetch playlists")

    if limit is None:
        limit = getattr(settings, "RESPONSE_DATA_LIMIT", 20)

    headers = {
        "Authorization": f"Bearer {access_token}",
    }

    playlists: List[dict] = []
    next_offset: Optional[int] = None

    url = f"{settings.SPOTIFY_PLAYLISTS_URL}?offset={offset}&limit={limit}"

    while True:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data: Dict[str, Any] = response.json()

        items = data.get("items", []) or []
        playlists.extend(items)

        next_url = data.get("next")
        if not next_url:
            next_offset = None
            break

        # Determine the next offset from the next URL
        qs = parse_qs(urlparse(next_url).query)
        try:
            next_offset = int(qs.get("offset", [offset])[0])
        except (TypeError, ValueError):
            next_offset = None

        if not all_pages:
            # Caller will use next_offset if they want to fetch more pages
            break

        # Continue fetching subsequent pages
        url = next_url

    return playlists, next_offset


PLAYLIST_BASE_URL = "https://api.spotify.com/v1/playlists"


def fetch_spotify_playlist_with_tracks(
    access_token: str,
    playlist_id: str,
    offset: int = 0,
    limit: Optional[int] = None,
) -> Tuple[Dict[str, Any], List[dict], Dict[str, Optional[int]]]:
    """
    Fetch a single playlist (metadata) and a page of its tracks from Spotify.

    Returns (playlist, tracks, page_info) where:
    - playlist: the playlist object from Spotify
    - tracks: list of track items (Spotify playlist track objects)
    - page_info: dict with offset, limit, total, next_offset, previous_offset
    """
    if not access_token:
        raise ValueError("access_token is required to fetch playlist tracks")
    if not playlist_id:
        raise ValueError("playlist_id is required to fetch playlist tracks")

    if limit is None:
        limit = getattr(settings, "RESPONSE_DATA_LIMIT", 20)

    headers = {
        "Authorization": f"Bearer {access_token}",
    }

    playlist_url = f"{PLAYLIST_BASE_URL}/{playlist_id}"

    # Fetch playlist metadata
    playlist_response = requests.get(playlist_url, headers=headers, timeout=10)
    playlist_response.raise_for_status()
    playlist: Dict[str, Any] = playlist_response.json()

    # Fetch a page of tracks
    tracks_url = f"{playlist_url}/tracks?offset={offset}&limit={limit}"
    tracks_response = requests.get(tracks_url, headers=headers, timeout=10)
    tracks_response.raise_for_status()
    tracks_data: Dict[str, Any] = tracks_response.json()

    tracks: List[dict] = tracks_data.get("items", []) or []

    next_url = tracks_data.get("next")
    prev_url = tracks_data.get("previous")

    def _extract_offset(url: Optional[str]) -> Optional[int]:
        if not url:
            return None
        qs = parse_qs(urlparse(url).query)
        try:
            return int(qs.get("offset", [0])[0])
        except (TypeError, ValueError):
            return None

    page_info: Dict[str, Optional[int]] = {
        "offset": tracks_data.get("offset", offset),
        "limit": tracks_data.get("limit", limit),
        "total": tracks_data.get("total"),
        "next_offset": _extract_offset(next_url),
        "previous_offset": _extract_offset(prev_url),
    }

    return playlist, tracks, page_info

