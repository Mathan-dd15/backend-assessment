"""
Pytest configuration and fixtures for CDP tests.
"""
import pytest
from django.utils import timezone
from datetime import timedelta
import uuid

from cdp.domains.models import (
    Account, TrackingUser, Event, Segment, Integration,
    SegmentMembership, SegmentExport
)


@pytest.fixture
def account(db):
    """Create a test account."""
    return Account.objects.create(
        name="Test Account",
        api_key="test_api_key_123",
        timezone="UTC",
        event_retention_days=90
    )


@pytest.fixture
def another_account(db):
    """Create another account for multi-tenancy tests."""
    return Account.objects.create(
        name="Another Account",
        api_key="another_api_key_456",
        timezone="UTC",
        event_retention_days=90
    )


@pytest.fixture
def tracking_user(db, account):
    """Create a test tracking user."""
    return TrackingUser.objects.create(
        account=account,
        external_id="user_123",
        anonymous_id="anon_abc",
        properties={
            "email": "test@example.com",
            "name": "Test User",
            "plan": "premium"
        }
    )


@pytest.fixture
def segment(db, account):
    """Create a test segment."""
    return Segment.objects.create(
        account=account,
        name="Test Segment",
        description="Users who purchased in last 30 days",
        filters={
            "rules": [
                {
                    "type": "event",
                    "event_type": "purchase",
                    "timeframe": {"value": 30, "unit": "days"},
                    "operator": "exists"
                }
            ],
            "logic": "AND"
        },
        is_active=True
    )


@pytest.fixture
def integration(db, account):
    """Create a test integration."""
    return Integration.objects.create(
        account=account,
        platform="facebook",
        name="Test Facebook Integration",
        credentials={
            "access_token": "fake_token",
            "ad_account_id": "123456"
        },
        status="active",
        rate_limit_per_hour=100
    )


@pytest.fixture
def create_event(db, account, tracking_user):
    """Factory fixture to create events."""
    def _create_event(
        event_type="page_view",
        properties=None,
        timestamp=None,
        user=None
    ):
        return Event.objects.create(
            account=account,
            user=user or tracking_user,
            event_type=event_type,
            properties=properties or {},
            timestamp=timestamp or timezone.now(),
            idempotency_key=str(uuid.uuid4())
        )
    return _create_event


@pytest.fixture
def create_events_bulk(db, account, tracking_user):
    """Factory fixture to create multiple events."""
    def _create_events(count=10, event_type="page_view", days_ago=0):
        events = []
        base_time = timezone.now() - timedelta(days=days_ago)
        
        for i in range(count):
            event = Event(
                account=account,
                user=tracking_user,
                event_type=event_type,
                properties={"index": i},
                timestamp=base_time + timedelta(minutes=i),
                idempotency_key=str(uuid.uuid4())
            )
            events.append(event)
        
        return Event.objects.bulk_create(events)
    
    return _create_events

