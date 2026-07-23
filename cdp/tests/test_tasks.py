"""
Tests for Celery task behavior.
"""
import pytest
from unittest.mock import Mock, patch

from cdp.domains.models import SegmentExport, SegmentMembership
from cdp.utilities.tasks import sync_segment_to_integration_task


@pytest.mark.django_db
class TestSegmentExportIdempotency:
    """Tests for retry-safe segment exports."""

    def test_completed_export_is_not_processed_again(self, segment, integration):
        export = SegmentExport.objects.create(
            segment=segment,
            integration=integration,
            status='completed',
            external_audience_id='audience-123'
        )

        with patch('cdp.utilities.tasks.create_integration_client') as create_client:
            result = sync_segment_to_integration_task.run(
                str(segment.id),
                str(integration.id),
                str(export.id)
            )

        assert result == {
            'status': 'already_completed',
            'export_id': str(export.id),
            'external_audience_id': 'audience-123',
        }
        create_client.assert_not_called()

    def test_existing_pending_export_is_reused(self, segment, integration, tracking_user):
        export = SegmentExport.objects.create(
            segment=segment,
            integration=integration,
            status='pending',
            external_audience_id='audience-123'
        )
        SegmentMembership.objects.create(segment=segment, user=tracking_user)
        client = Mock()
        client.add_users_to_audience.return_value = {
            'success_count': 1,
            'failure_count': 0,
            'total': 1,
        }

        with patch('cdp.utilities.tasks.create_integration_client', return_value=client):
            result = sync_segment_to_integration_task.run(
                str(segment.id),
                str(integration.id)
            )

        export.refresh_from_db()
        assert result['status'] == 'success'
        assert result['export_id'] == str(export.id)
        assert export.status == 'completed'
        assert SegmentExport.objects.filter(segment=segment, integration=integration).count() == 1
        client.create_audience.assert_not_called()
        client.add_users_to_audience.assert_called_once_with(
            'audience-123',
            ['test@example.com']
        )

    def test_export_reuses_audience_from_previous_failed_attempt(
        self, segment, integration, tracking_user
    ):
        failed_export = SegmentExport.objects.create(
            segment=segment,
            integration=integration,
            status='failed',
            external_audience_id='audience-123'
        )
        SegmentMembership.objects.create(segment=segment, user=tracking_user)
        client = Mock()
        client.add_users_to_audience.return_value = {
            'success_count': 1,
            'failure_count': 0,
            'total': 1,
        }

        with patch('cdp.utilities.tasks.create_integration_client', return_value=client):
            result = sync_segment_to_integration_task.run(
                str(segment.id),
                str(integration.id)
            )

        failed_export.refresh_from_db()
        assert result['status'] == 'success'
        assert failed_export.status == 'completed'
        assert failed_export.external_audience_id == 'audience-123'
        client.create_audience.assert_not_called()
