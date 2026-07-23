"""
Celery background tasks for CDP operations.

Tasks for:
- Segment membership refresh
- Integration syncs
- Data cleanup
- Analytics

MID-LEVEL CHALLENGES:
- Implement proper task retry logic
- Handle rate limiting across parallel workers
- Add task monitoring and alerting
- Implement task chaining and workflows
- Add idempotency
"""
from celery import shared_task, group, chain
from celery.utils.log import get_task_logger
from django.utils import timezone
from django.db import transaction
from typing import List, Dict, Any
import time

from cdp.domains.models import (
    Segment, Integration, SegmentExport, SegmentMembership, Account
)
from cdp.audience.engine import refresh_segment as refresh_segment_sync
from cdp.integrations.factory import create_integration_client

logger = get_task_logger(__name__)


@shared_task(bind=True, max_retries=3)
def refresh_segment_task(self, segment_id: str) -> Dict[str, Any]:
    """
    Refresh a segment's membership.
    
    This task computes which users match the segment criteria
    and updates the SegmentMembership table.
    
    TODO for candidates:
    - Add proper retry with exponential backoff
    - Implement task locking to prevent concurrent refreshes
    - Add progress tracking for large segments
    - Handle partial failures gracefully
    """
    try:
        logger.info(f"Refreshing segment {segment_id}")
        
        # TODO: Add distributed lock to prevent concurrent execution
        # Use Redis or database-level locks
        
        result = refresh_segment_sync(segment_id)
        
        logger.info(f"Segment {segment_id} refreshed: {result}")
        return result
        
    except Exception as exc:
        logger.error(f"Error refreshing segment {segment_id}: {exc}")
        
        # TODO: Implement exponential backoff
        # Current: Fixed retry delay (not optimal)
        # Should: Increase delay with each retry
        
        # Retry with exponential backoff
        # countdown = 2 ** self.request.retries  # TODO: Add jitter
        raise self.retry(exc=exc, countdown=60)


@shared_task
def refresh_all_segments_task() -> Dict[str, Any]:
    """
    Refresh all active segments.
    
    This is typically run on a schedule (e.g., every hour).
    
    TODO for candidates:
    - Implement parallel processing with rate limiting
    - Add priority queue for important segments
    - Monitor task failures and alert
    - Implement incremental refresh strategy
    """
    active_segments = Segment.objects.filter(is_active=True)
    
    total = active_segments.count()
    logger.info(f"Refreshing {total} active segments")
    
    # TODO: Implement parallel processing with Celery groups
    # Current: Sequential processing (SLOW!)
    # Should: Use Celery groups for parallel execution
    
    results = []
    for segment in active_segments:
        # TODO: This runs sequentially - very slow!
        # Candidates should use: group([refresh_segment_task.s(str(s.id)) for s in segments])()
        result = refresh_segment_task.delay(str(segment.id))
        results.append(result)
    
    return {
        'total_queued': len(results),
        'status': 'queued'
    }


@shared_task(bind=True, max_retries=5)
def sync_segment_to_integration_task(
    self,
    segment_id: str,
    integration_id: str,
    export_id: str = None
) -> Dict[str, Any]:
    """
    Sync a segment to an external integration.
    
    This pushes segment members to Facebook, Google Ads, etc.
    
    CRITICAL GAPS for candidates:
    1. Rate limiting not implemented properly
    2. No coordination between parallel workers
    3. Idempotency incomplete
    4. No circuit breaker for failing integrations
    5. Batch size not optimized
    
    TODO for candidates:
    - Implement per-integration rate limiting
    - Add Redis-based coordination for parallel workers
    - Make fully idempotent (safe to retry)
    - Add circuit breaker pattern
    - Optimize batch sizes per platform
    """
    export = None

    try:
        segment = Segment.objects.get(id=segment_id)
        integration = Integration.objects.get(id=integration_id)
        
        logger.info(f"Syncing segment {segment.name} to {integration.platform}")
        
        with transaction.atomic():
            if export_id:
                export = SegmentExport.objects.select_for_update().get(
                    id=export_id,
                    segment=segment,
                    integration=integration
                )
            else:
                completed_export = SegmentExport.objects.filter(
                    segment=segment,
                    integration=integration,
                    status='completed'
                ).order_by('-completed_at', '-created_at').first()
                if completed_export:
                    return {
                        'status': 'already_completed',
                        'export_id': str(completed_export.id),
                        'external_audience_id': completed_export.external_audience_id,
                    }

                export = SegmentExport.objects.select_for_update().filter(
                    segment=segment,
                    integration=integration,
                    status__in=['pending', 'processing', 'failed']
                ).order_by('-created_at').first()

                if not export:
                    export, _ = SegmentExport.objects.get_or_create(
                        segment=segment,
                        integration=integration,
                        status='pending',
                        defaults={
                            'started_at': timezone.now(),
                        }
                    )

            if export.status == 'completed':
                return {
                    'status': 'already_completed',
                    'export_id': str(export.id),
                    'external_audience_id': export.external_audience_id,
                }

            existing_audience_id = export.external_audience_id or SegmentExport.objects.filter(
                segment=segment,
                integration=integration
            ).exclude(
                external_audience_id=''
            ).order_by('-created_at').values_list(
                'external_audience_id',
                flat=True
            ).first()

            export.status = 'processing'
            export.started_at = export.started_at or timezone.now()
            export.completed_at = None
            export.error_message = ''
            export.attempt_count += 1
            if existing_audience_id and not export.external_audience_id:
                export.external_audience_id = existing_audience_id
            export.save()
        
        # TODO: Implement rate limiting!
        # Challenge: Multiple workers might be syncing to same integration
        # Need distributed rate limiting (Redis-based)
        
        # INCOMPLETE: This doesn't handle rate limits across workers!
        if not _check_integration_rate_limit(integration):
            logger.warning(f"Rate limit exceeded for {integration.platform}")
            # TODO: Implement exponential backoff
            raise self.retry(countdown=300)  # Fixed 5min - should be dynamic!
        
        # Get segment members to sync
        # TODO: Implement delta sync (only new/changed members)
        memberships = SegmentMembership.objects.filter(
            segment=segment,
            export_status='pending'  # Only sync pending members
        ).select_related('user')[:10000]  # Limit batch size
        
        if not memberships:
            logger.info("No pending members to sync")
            export.status = 'completed'
            export.completed_at = timezone.now()
            export.save()
            return {'status': 'no_changes', 'export_id': str(export.id)}
        
        # Extract user identifiers (emails)
        # TODO: Support multiple identifier types (phone, MADID, etc.)
        user_emails = []
        for membership in memberships:
            # TODO: Get email from user properties
            email = membership.user.properties.get('email')
            if email:
                user_emails.append(email)
        
        if not user_emails:
            logger.warning("No valid user emails found")
            export.status = 'failed'
            export.error_message = "No valid user identifiers"
            export.save()
            return {'status': 'failed', 'reason': 'no_identifiers'}
        
        # Create integration client
        client = create_integration_client(
            integration.platform,
            integration.credentials,
            integration.config
        )
        
        # TODO: Check if audience exists, create if not
        external_audience_id = export.external_audience_id
        if not external_audience_id:
            external_audience_id = client.create_audience(
                name=f"{segment.name} (CDP)",
                description=segment.description or ""
            )
            export.external_audience_id = external_audience_id
            export.save()
        
        # Sync users to platform
        sync_result = client.add_users_to_audience(
            external_audience_id,
            user_emails
        )
        
        # Update export record
        export.user_count = sync_result['success_count']
        export.status = 'completed'
        export.completed_at = timezone.now()
        export.save()
        
        # Mark memberships as exported
        # TODO: Handle partial failures - some users might have failed
        SegmentMembership.objects.filter(
            id__in=[m.id for m in memberships]
        ).update(
            export_status='exported',
            last_exported_at=timezone.now()
        )
        
        # Update integration sync time
        integration.last_sync_at = timezone.now()
        integration.status = 'active'
        integration.save()
        
        logger.info(f"Sync completed: {sync_result}")
        
        return {
            'status': 'success',
            'export_id': str(export.id),
            **sync_result
        }
        
    except Exception as exc:
        logger.error(f"Error syncing segment {segment_id} to integration {integration_id}: {exc}")
        
        # Update export record
        if export:
            try:
                export.status = 'failed'
                export.error_message = str(exc)
                export.save()
            except:
                pass
        
        # TODO: Implement smarter retry logic
        # - Don't retry on authentication errors (fix credentials first)
        # - Exponential backoff for rate limits
        # - Circuit breaker for consistently failing integrations
        
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


def _check_integration_rate_limit(integration: Integration) -> bool:
    """
    Check if integration is within rate limits.
    
    INCOMPLETE IMPLEMENTATION!
    
    TODO for candidates:
    - Implement Redis-based distributed rate limiting
    - Use token bucket or sliding window algorithm
    - Coordinate across multiple Celery workers
    - Handle burst traffic appropriately
    
    This is a CRITICAL challenge for mid-level engineers!
    """
    # STUB: Always returns True (no rate limiting!)
    # Candidates must implement proper rate limiting
    
    logger.warning("Rate limiting not implemented - always allowing requests")
    return True


@shared_task
def cleanup_old_events_task() -> Dict[str, int]:
    """
    Clean up old events based on account retention policies.
    
    This task runs periodically to delete expired events.
    
    TODO for candidates:
    - Add progress tracking
    - Implement batched deletion for large datasets
    - Add safety checks to prevent accidental deletion
    - Log deletion statistics
    """
    total_deleted = 0
    
    for account in Account.objects.all():
        retention_days = account.event_retention_days
        cutoff_date = timezone.now() - timezone.timedelta(days=retention_days)
        
        # TODO: Batch delete for better performance
        deleted_count = account.events.filter(
            timestamp__lt=cutoff_date
        ).delete()[0]
        
        total_deleted += deleted_count
        logger.info(f"Deleted {deleted_count} old events for account {account.name}")
    
    return {'total_deleted': total_deleted}


# Periodic task schedule (configured in Celery beat)
# TODO: Add this to celery beat configuration
"""
from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    'refresh-all-segments': {
        'task': 'cdp.utilities.tasks.refresh_all_segments_task',
        'schedule': crontab(minute=0),  # Every hour
    },
    'cleanup-old-events': {
        'task': 'cdp.utilities.tasks.cleanup_old_events_task',
        'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM
    },
}
"""

