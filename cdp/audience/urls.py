"""
URL routing for audience API.
"""
from django.urls import path
from .views import (
    SegmentListView,
    SegmentDetailView,
    SegmentRefreshView,
    SegmentMembershipView,
)

urlpatterns = [
    path('segments/', SegmentListView.as_view(), name='segment-list'),
    path('segments/<uuid:segment_id>/', SegmentDetailView.as_view(), name='segment-detail'),
    path('segments/<uuid:segment_id>/refresh/', SegmentRefreshView.as_view(), name='segment-refresh'),
    path('segments/<uuid:segment_id>/members/', SegmentMembershipView.as_view(), name='segment-members'),
]

