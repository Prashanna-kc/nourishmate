from django.db import models
from django.conf import settings
class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    timezone = models.CharField(max_length=64, default='UTC')
    theme = models.CharField(max_length=10, choices=[('light','Light'),('dark','Dark')], default='light')
    notifications = models.BooleanField(default=False)
    ai_consent = models.BooleanField(default=False)
    remember_chat = models.BooleanField(default=False)
    garden_style = models.CharField(max_length=10, choices=[('meadow','Meadow'),('moonlight','Moonlight')], default='meadow')
class Owned(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    class Meta:
        abstract = True
class Reminder(Owned):
    title = models.CharField(max_length=140)
    due_at = models.DateTimeField()
    completed = models.BooleanField(default=False)
    class Meta:
        ordering = ['due_at']
class Appointment(Owned):
    professional = models.CharField(max_length=140)
    due_at = models.DateTimeField()
    notes = models.TextField(max_length=4000, blank=True)
    class Meta:
        ordering = ['due_at']
class Journal(Owned):
    title = models.CharField(max_length=140)
    body = models.TextField(max_length=10000)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at']
class Bloom(Owned):
    day = models.DateField()
    activity = models.CharField(max_length=40)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['owner','day','activity'], name='one_bloom_per_activity_day')]
        ordering = ['day','id']
class ChatMessage(Owned):
    role = models.CharField(max_length=10)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['id']
class Device(Owned):
    name = models.CharField(max_length=80)
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(null=True, blank=True)
class DeviceEvent(models.Model):
    device = models.ForeignKey(Device, on_delete=models.CASCADE)
    event = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
