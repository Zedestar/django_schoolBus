from django.db import models
from django.contrib.auth.models import AbstractUser

# Create your models here.

class CustomUser(AbstractUser):
    
    ROLES = (
        ('parent', 'Parent'),
        ('teacher_incharge', 'Teacher in Charge'),
        ('driver', 'Driver')
    )

    role = models.CharField(max_length=20, choices=ROLES)
    profile_pic = models.ImageField(upload_to='profile_pics', null=True, blank=True)
    phone_number = models.CharField(max_length=15,)

    
    
    role = models.CharField(max_length=20, choices=())
    profile_pic = models.ImageField(upload_to='profile_pics', null=True, blank=True)
    phone_number = models.CharField(max_length=15,)
