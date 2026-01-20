from datetime import timedelta
from django.utils import timezone  # Fixed: was importing from time module
from django.contrib.auth import login, logout  # Fixed: added login import
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
import secrets
from django.http import HttpRequest
from django.conf import settings
from urllib.parse import urlencode
import base64
import requests

from auth.models import SpotifyProfile

def login_view(request):
    return render(request, "auth/login.html")


def spotify_authorize(request: HttpRequest):
    """
    Step 1: Request User Authorization
    Redirects user to Spotify authorization page following the Authorization Code Flow
    https://developer.spotify.com/documentation/web-api/tutorials/code-flow
    """

    # Generate state parameter for CSRF protection (strongly recommended)
    state = secrets.token_urlsafe(32)
    request.session['spotify_oauth_state'] = state

    # Scopes: user-read-email and user-read-private to get email
    scopes = "user-read-email user-read-private"

    params = {
        "response_type": "code",
        "client_id": settings.SPOTIFY_CLIENT_ID,
        "redirect_uri": settings.SPOTIFY_REDIRECT_URI,
        "scope": scopes,
        "state": state,
    }

    query_string = urlencode(params)
    auth_url = f"{settings.SPOTIFY_AUTH_URL}?{query_string}"  # Fixed: changed SPOTIFY_AUTHORIZE_URL to SPOTIFY_AUTH_URL
    return redirect(auth_url)

def spotify_callback(request: HttpRequest):
    """
    Step 2 & 3: Handle callback and exchange authorization code for access token
    Following the Authorization Code Flow from Spotify documentation
    https://developer.spotify.com/documentation/web-api/tutorials/code-flow
    """
    # Verify state parameter (CSRF protection)
    state = request.GET.get("state")
    stored_state = request.session.get("spotify_oauth_state")

    if not state or state != stored_state:
        return render(request, "auth/error.html", {"error": "State mismatch. Possible CSRF attack. Please try again."})

    #Remove state from session after verification
    if "spotify_oauth_state" in request.session:
        del request.session["spotify_oauth_state"]

    #Check for errors from Spotify
    error = request.GET.get("error")
    if error:
        return render(request, "auth/error.html", {"error": f"Spotify authentication error: {error}"})
    
    code = request.GET.get("code")
    if not code:
        return render(request, "auth/error.html", {"error": "Authorization code not found. Please try again."})
    

    #Step 3: Request access token
    # Exchange authorization code for access token

    token_data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": settings.SPOTIFY_REDIRECT_URI,
    }

    #Encode client credentials as Base64 (required by Spotify API)
    client_creds = f"{settings.SPOTIFY_CLIENT_ID}:{settings.SPOTIFY_CLIENT_SECRET}"
    encoded_creds = base64.b64encode(client_creds.encode()).decode()

    headers = {
        "Authorization": f"Basic {encoded_creds}",
        "Content-Type": "application/x-www-form-urlencoded",
    }

    try:
        token_response = requests.post(settings.SPOTIFY_TOKEN_URL, headers=headers, data=token_data)
        token_response.raise_for_status()
        token_json = token_response.json()


        #Extract access token, refresh token, and expires in
        access_token = token_json.get("access_token")
        refresh_token = token_json.get("refresh_token")
        expires_in = token_json.get("expires_in", 3600) #Default to 1 hour if not provided
        token_type = token_json.get("token_type", "Bearer")
        scope = token_json.get("scope", "")

        if not access_token:
            return render(request, "auth/error.html", {"error": "Access token not found. Please try again."})

        #Get info from spotify using access token
        user_info_request_headers = {
            "Authorization": f"{token_type} {access_token}",
        }
        user_response = requests.get(settings.SPOTIFY_USER_INFO_URL, headers=user_info_request_headers)
        user_response.raise_for_status()
        user_data = user_response.json()

        spotify_id = user_data.get("id")
        email = user_data.get("email")
        display_name = user_data.get("display_name", "")

        if not email:
            return render(request, "auth/error.html", {"error": "Email not found. Please try again."})

        if not spotify_id:
            return render(request, "auth/error.html", {"error": "Spotify ID not found. Please try again."})

        #Create or get user
        user, created = User.objects.get_or_create(
            email=email, 
            defaults={
                "username": email.split("@")[0] or f"spotify_user_{spotify_id[:8]}",
                "first_name": display_name.split(" ")[0] if display_name else "",
                "last_name": " ".join(display_name.split(" ")[1:]) if display_name and len(display_name.split(" ")) > 1 else "",
            }
        )

        #Update or create SpotifyProfile
        SpotifyProfile.objects.update_or_create(
            user=user, 
            defaults={
                "spotify_id": spotify_id,
                "access_token": access_token,
                "refresh_token": refresh_token or "",
                "token_expires_at": timezone.now() + timedelta(seconds=expires_in),
            }
        )

        #Login user
        login(request, user)

        #Redirect to home page
        return redirect(settings.LOGIN_REDIRECT_URL)  # Fixed: was redirect("home")

    except requests.exceptions.HTTPError as e:
        error_msg = f"HTTP error from Spotify API: {str(e)}"
        if hasattr(e.response, 'text'):
            error_msg += f" - {e.response.text}"
        return render(request, "auth/error.html", {"error": error_msg})
    except requests.exceptions.RequestException as e:
        return render(request, "auth/error.html", {
            "error": f"Error communicating with Spotify: {str(e)}"
        })
    except Exception as e:
        return render(request, "auth/error.html", {
            "error": f"An unexpected error occurred: {str(e)}"
        })


def logout_view(request: HttpRequest):
    """
    Log out the user and clear their Spotify profile
    """
    logout(request)
    return redirect(settings.LOGOUT_REDIRECT_URL)  # Fixed: was redirect("login")