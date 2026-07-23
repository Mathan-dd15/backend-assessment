"""
Tests for webhook event ingestion API.

TODO for candidates: Complete these tests and add more edge cases.
"""
import pytest
from django.urls import reverse
from rest_framework import status
from cdp.domains.models import Event, TrackingUser


@pytest.mark.django_db
class TestEventIngest:
    """Tests for POST /api/webhook/events/"""
    
    def test_ingest_single_event_success(self, client, account, tracking_user):
        """
        Test ingesting a single event successfully.
        
        TODO: Verify event is created with correct data.
        """
        url = reverse('event-ingest')
        payload = {
            'api_key': account.api_key,
            'events': [
                {
                    'event_type': 'page_view',
                    'user_id': tracking_user.external_id,
                    'timestamp': '2024-01-15T12:00:00Z',
                    'properties': {
                        'page': '/home',
                        'referrer': 'google.com'
                    }
                }
            ]
        }
        
        response = client.post(url, payload, content_type='application/json')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['processed'] == 1
        assert response.data['failed'] == 0
        
        # TODO: Verify event was created in database
        # assert Event.objects.filter(account=account).count() == 1
    
    def test_ingest_with_invalid_api_key(self, client):
        """
        Test that invalid API key returns 401.
        
        TODO: Complete this test.
        """
        url = reverse('event-ingest')
        payload = {
            'api_key': 'invalid_key',
            'events': [{'event_type': 'test'}]
        }
        
        response = client.post(url, payload, content_type='application/json')
        
        # TODO: Add assertions
        pass
    
    def test_deduplication_with_idempotency_key(self, client, account, tracking_user):
        """
        Test that events with same idempotency_key are deduplicated.
        """
        url = reverse('event-ingest')
        payload = {
            'api_key': account.api_key,
            'events': [
                {
                    'event_type': 'purchase',
                    'user_id': tracking_user.external_id,
                    'idempotency_key': 'purchase-001',
                    'properties': {'amount': 99}
                }
            ]
        }

        first_response = client.post(url, payload, content_type='application/json')
        second_response = client.post(url, payload, content_type='application/json')

        assert first_response.status_code == status.HTTP_200_OK
        assert first_response.data['processed'] == 1
        assert second_response.status_code == status.HTTP_200_OK
        assert second_response.data['processed'] == 0
        assert second_response.data['failed'] == 0
        assert Event.objects.filter(
            account=account,
            idempotency_key='purchase-001'
        ).count() == 1

    def test_events_without_idempotency_key_are_processed(self, client, account, tracking_user):
        """
        Test that events without idempotency_key are not deduplicated.
        """
        url = reverse('event-ingest')
        payload = {
            'api_key': account.api_key,
            'events': [
                {
                    'event_type': 'page_view',
                    'user_id': tracking_user.external_id,
                    'properties': {'page': '/pricing'}
                }
            ]
        }

        first_response = client.post(url, payload, content_type='application/json')
        second_response = client.post(url, payload, content_type='application/json')

        assert first_response.status_code == status.HTTP_200_OK
        assert second_response.status_code == status.HTTP_200_OK
        assert first_response.data['processed'] == 1
        assert second_response.data['processed'] == 1
        assert Event.objects.filter(
            account=account,
            event_type='page_view',
            idempotency_key__isnull=True
        ).count() == 2

    def test_events_with_different_idempotency_keys_are_processed(
        self, client, account, tracking_user
    ):
        """
        Test that unique idempotency_key values create distinct events.
        """
        url = reverse('event-ingest')
        payload = {
            'api_key': account.api_key,
            'events': [
                {
                    'event_type': 'signup',
                    'user_id': tracking_user.external_id,
                    'idempotency_key': 'signup-001'
                },
                {
                    'event_type': 'signup',
                    'user_id': tracking_user.external_id,
                    'idempotency_key': 'signup-002'
                }
            ]
        }

        response = client.post(url, payload, content_type='application/json')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['processed'] == 2
        assert response.data['failed'] == 0
        assert Event.objects.filter(account=account, event_type='signup').count() == 2

    def test_same_idempotency_key_allowed_across_accounts(
        self, client, account, another_account, tracking_user
    ):
        """
        Test that idempotency keys are scoped to each account.
        """
        other_user = TrackingUser.objects.create(
            account=another_account,
            external_id='other_user_123'
        )
        url = reverse('event-ingest')

        account_payload = {
            'api_key': account.api_key,
            'events': [
                {
                    'event_type': 'purchase',
                    'user_id': tracking_user.external_id,
                    'idempotency_key': 'shared-key'
                }
            ]
        }
        other_account_payload = {
            'api_key': another_account.api_key,
            'events': [
                {
                    'event_type': 'purchase',
                    'user_id': other_user.external_id,
                    'idempotency_key': 'shared-key'
                }
            ]
        }

        first_response = client.post(url, account_payload, content_type='application/json')
        second_response = client.post(url, other_account_payload, content_type='application/json')

        assert first_response.status_code == status.HTTP_200_OK
        assert second_response.status_code == status.HTTP_200_OK
        assert first_response.data['processed'] == 1
        assert second_response.data['processed'] == 1
        assert Event.objects.filter(idempotency_key='shared-key').count() == 2
        assert Event.objects.filter(account=account, idempotency_key='shared-key').count() == 1
        assert Event.objects.filter(
            account=another_account,
            idempotency_key='shared-key'
        ).count() == 1
    
    def test_batch_event_ingestion(self, client, account):
        """
        Test ingesting multiple events in one request.
        
        TODO: Test batch processing efficiency.
        """
        pass
    
    def test_missing_required_fields(self, client, account):
        """
        Test validation of required fields.
        
        TODO: Test various missing field scenarios.
        """
        url = reverse('event-ingest')

        response = client.post(
            url,
            {'events': [{'event_type': 'page_view'}]},
            content_type='application/json'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['error'] == 'Invalid request payload'
        assert response.data['details'][0]['field'] == 'api_key'

        response = client.post(
            url,
            {'api_key': account.api_key, 'events': [{}]},
            content_type='application/json'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['details'][0]['field'] == 'events.0.event_type'

        response = client.post(
            url,
            {
                'api_key': account.api_key,
                'events': [{'event_type': '   '}]
            },
            content_type='application/json'
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['details'][0]['field'] == 'events.0.event_type'


@pytest.mark.django_db
class TestEventStats:
    """Tests for GET /api/webhook/events/stats/"""
    
    def test_get_event_stats(self, client, account, create_events_bulk):
        """
        Test retrieving event statistics.
        
        TODO for candidates: This view has N+1 query problems!
        Add a test that counts queries and proves optimization.
        """
        # Create some events
        create_events_bulk(count=10)
        
        url = reverse('event-stats')
        response = client.get(url, {'api_key': account.api_key})
        
        assert response.status_code == status.HTTP_200_OK
        
        # TODO: Add query count assertion to prove N+1 is fixed
        # Use django-silk or pytest-django's assertNumQueries
    
    def test_multi_tenant_isolation(self, client, account, another_account, create_event):
        """
        Test that stats only show events for the authenticated account.
        
        TODO for candidates: Critical security test!
        Ensure account A cannot see account B's data.
        """
        # Create event for account A
        event_a = create_event(account=account)
        
        # Create event for account B
        # TODO: Create event for another_account
        
        # Request stats for account A
        url = reverse('event-stats')
        response = client.get(url, {'api_key': account.api_key})
        
        # TODO: Verify only account A's events are returned
        pass

