from django.db import models

# Create your models here.
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager

class UserManager(BaseUserManager):
    def create_user(self, username, password=None, **extra_fields):
        if not username:
            raise ValueError("Please provide the username!")

        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

class User(AbstractBaseUser):
    ROLE_CHOICES = [
        ('ADMIN', 'Admin'),
        ('AUDITOR', 'Auditor'),
        ('TECHNICIAN', 'Technician')
    ]

    # Not Null is not needed to written because it is the default field.
    username = models.CharField(max_length=150, unique=True)
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    password_changed_by_admin = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    last_login = None

    objects = UserManager()

    USERNAME_FIELD = 'username'

    def __str__(self):
        return self.username