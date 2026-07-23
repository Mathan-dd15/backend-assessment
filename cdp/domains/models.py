"""
Core domain models for the CDP.

This module contains the foundational data models:
- Account: Multi-tenant account isolation
- TrackingUser: Users being tracked across events
- Event: Raw tracking events from customer websites
- Segment: Audience definitions with filter rules
- Integration: External platform connections (Facebook, Google Ads)
- SegmentMembership: Which users belong to which segments
"""
from django.db import models
from django.utils import timezone
import uuid


class Account(models.Model):
    """
    Multi-tenant account model.
    Each account represents a customer using the CDP.
    
    CRITICAL: All queries MUST filter by account_id to ensure data isolation.
    TODO for candidates: Audit all queries for proper account filtering.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    api_key = models.CharField(max_length=255, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Settings
    timezone = models.CharField(max_length=50, default='UTC')
    event_retention_days = models.IntegerField(default=90)
    
    class Meta:
        db_table = 'accounts'
        
    def __str__(self):
        return f"{self.name} ({self.id})"


class TrackingUser(models.Model):
    """
    Represents a user being tracked across events.
    Users are identified by external_id (from customer's system).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='users')
    external_id = models.CharField(max_length=255)  # Customer's user ID
    anonymous_id = models.CharField(max_length=255, null=True, blank=True)  # Cookie-based ID
    
    # User properties (for segment filtering)
    properties = models.JSONField(default=dict)
    
    # Timestamps
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tracking_users'
        unique_together = [['account', 'external_id']]
        # NOTE: Missing index on account + last_seen_at for performance
        # TODO for candidates: Add appropriate indexes
        
    def __str__(self):
        return f"User {self.external_id} (Account: {self.account_id})"


class Event(models.Model):
    """
    Raw tracking events from customer websites.
    
    Events power audience segments and are the core data of the CDP.
    High volume - expect millions of events per account.
    
    PERFORMANCE NOTE: This table will have N+1 query issues in list views.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='events')
    user = models.ForeignKey(TrackingUser, on_delete=models.CASCADE, related_name='events', null=True)
    
    # Event data
    event_type = models.CharField(max_length=255, db_index=True)  # e.g., 'page_view', 'purchase', 'signup'
    properties = models.JSONField(default=dict)  # Event-specific data
    
    # Deduplication
    idempotency_key = models.CharField(max_length=255, null=True, blank=True)
    
    # Timestamps
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    received_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'events'
        indexes = [
            models.Index(fields=['account', 'event_type', 'timestamp']),
            # NOTE: Missing composite index for segment queries
            # TODO for candidates: Identify and add missing indexes
        ]
        ordering = ['-timestamp']
        
    def __str__(self):
        return f"{self.event_type} at {self.timestamp}"


class Segment(models.Model):
    """
    Audience segment definition.
    
    Segments define rules for filtering users into audiences.
    Example: "Users who purchased in the last 30 days"
    
    Filter schema (example):
    {
        "rules": [
            {
                "type": "event",
                "event_type": "purchase",
                "timeframe": {"value": 30, "unit": "days"},
                "operator": "exists"
            }
        ],
        "logic": "AND"  # or "OR"
    }
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='segments')
    
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Segment definition
    filters = models.JSONField(default=dict)  # Complex filter rules
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Membership stats
    member_count = models.IntegerField(default=0)
    last_computed_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'segments'
        indexes = [
            models.Index(fields=['account', 'is_active']),
        ]
        
    def __str__(self):
        return f"{self.name} (Account: {self.account_id})"


class Integration(models.Model):
    """
    External platform integration (Facebook Ads, Google Ads, etc.)
    
    Stores credentials and configuration for syncing audiences.
    
    NOTE: This model has security concerns - credentials stored in plaintext.
    TODO for candidates: Consider encryption strategy.
    """
    PLATFORM_CHOICES = [
        ('facebook', 'Facebook Ads'),
        ('google_ads', 'Google Ads'),
        ('tiktok', 'TikTok Ads'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('error', 'Error'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='integrations')
    
    platform = models.CharField(max_length=50, choices=PLATFORM_CHOICES)
    name = models.CharField(max_length=255)
    
    # Credentials (TODO: Should be encrypted!)
    credentials = models.JSONField(default=dict)  # API keys, access tokens, etc.
    
    # Configuration
    config = models.JSONField(default=dict)  # Platform-specific settings
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    last_sync_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)
    
    # Rate limiting (per-integration limits)
    rate_limit_per_hour = models.IntegerField(default=100)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'integrations'
        unique_together = [['account', 'platform', 'name']]
        
    def __str__(self):
        return f"{self.platform}: {self.name}"


class SegmentMembership(models.Model):
    """
    Tracks which users belong to which segments.
    
    This is a high-volume table that powers audience exports.
    Recomputed periodically by Celery tasks.
    
    PERFORMANCE CRITICAL: Queries on this table must be optimized.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    segment = models.ForeignKey(Segment, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(TrackingUser, on_delete=models.CASCADE, related_name='segment_memberships')
    
    # Membership metadata
    added_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # For delta syncs - track what's been exported
    last_exported_at = models.DateTimeField(null=True, blank=True)
    export_status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending Export'),
            ('exported', 'Exported'),
            ('failed', 'Export Failed'),
        ],
        default='pending'
    )
    
    class Meta:
        db_table = 'segment_memberships'
        unique_together = [['segment', 'user']]
        indexes = [
            models.Index(fields=['segment', 'export_status']),
            models.Index(fields=['segment', 'added_at']),
            # TODO for candidates: Add indexes for common query patterns
        ]
        
    def __str__(self):
        return f"User {self.user_id} in Segment {self.segment_id}"


class SegmentExport(models.Model):
    """
    Tracks export jobs of segments to external platforms.
    Used for idempotency and debugging.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    segment = models.ForeignKey(Segment, on_delete=models.CASCADE, related_name='exports')
    integration = models.ForeignKey(Integration, on_delete=models.CASCADE, related_name='exports')
    
    # Export metadata
    user_count = models.IntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('processing', 'Processing'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
        ],
        default='pending'
    )
    
    # For retries and debugging
    attempt_count = models.IntegerField(default=0)
    error_message = models.TextField(blank=True)
    
    # External platform reference
    external_audience_id = models.CharField(max_length=255, blank=True)
    
    # Timestamps
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'segment_exports'
        indexes = [
            models.Index(fields=['segment', 'status', 'created_at']),
            models.Index(fields=['integration', 'status']),
        ]
        
    def __str__(self):
        return f"Export {self.id} - {self.status}"

