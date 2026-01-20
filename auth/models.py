from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class SpotifyProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    spotify_id = models.CharField(max_length=255)
    access_token = models.CharField(max_length=255)
    refresh_token = models.CharField(max_length=255)
    token_expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # This method returns the username of the associated user when a SpotifyProfile instance is printed or converted to a string.
    def __str__(self):
        return f"{self.user.username} - {self.spotify_id}"