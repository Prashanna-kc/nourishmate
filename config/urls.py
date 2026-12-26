from django.urls import path, include
urlpatterns = [path('', include('care.urls')), path('accounts/', include('django.contrib.auth.urls'))]
