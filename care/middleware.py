from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from django.utils import timezone
from .models import Profile
class UserTimezoneMiddleware:
    def __init__(self, get_response): self.get_response = get_response
    def __call__(self, request):
        timezone.deactivate()
        if request.user.is_authenticated:
            request.care_profile, _ = Profile.objects.get_or_create(user=request.user)
            try: timezone.activate(ZoneInfo(request.care_profile.timezone))
            except ZoneInfoNotFoundError: timezone.deactivate()
        try: return self.get_response(request)
        finally: timezone.deactivate()
