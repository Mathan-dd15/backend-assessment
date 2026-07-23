"""
URL configuration for CDP project.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/webhook/', include('cdp.webhook.urls')),
    path('api/audience/', include('cdp.audience.urls')),
    path('api/integrations/', include('cdp.integrations.urls')),
]

