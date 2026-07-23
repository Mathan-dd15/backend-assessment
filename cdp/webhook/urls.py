"""
URL routing for webhook API.
"""
from django.urls import path
from .views import EventIngestView, EventBatchView, EventStatsView

urlpatterns = [
    path('events/', EventIngestView.as_view(), name='event-ingest'),
    path('events/batch/', EventBatchView.as_view(), name='event-batch'),
    path('events/stats/', EventStatsView.as_view(), name='event-stats'),
]

