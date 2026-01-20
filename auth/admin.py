from django.contrib import admin
from .models import SpotifyProfile


@admin.register(SpotifyProfile)
class SpotifyProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "spotify_id", "created_at"]
    list_filter = ["created_at"]
    search_fields = ["user__username", "user__email", "spotify_id"]