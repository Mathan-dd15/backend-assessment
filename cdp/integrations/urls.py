"""
URL routing for integrations API.
"""
from django.urls import path
from .views import IntegrationListView, IntegrationSyncView, IntegrationTestView

urlpatterns = [
    path('', IntegrationListView.as_view(), name='integration-list'),
    path('<uuid:integration_id>/sync/<uuid:segment_id>/', IntegrationSyncView.as_view(), name='integration-sync'),
    path('<uuid:integration_id>/test/', IntegrationTestView.as_view(), name='integration-test'),
]

