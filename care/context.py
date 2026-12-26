def profile(request):
    return {'care_profile': getattr(request, 'care_profile', None)}
