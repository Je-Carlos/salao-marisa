from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    preferences = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "users"
