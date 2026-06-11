"""Señales del dominio de usuarios."""
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    """Garantiza que todo usuario tenga su Profile desde el nacimiento."""
    if created:
        Profile.objects.create(user=instance)
