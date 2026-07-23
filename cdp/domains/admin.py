"""
Django admin configuration for domain models.
"""
from django.contrib import admin
from .models import Account, TrackingUser, Event, Segment, Integration, SegmentMembership, SegmentExport


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ['name', 'id', 'created_at', 'event_retention_days']
    search_fields = ['name', 'api_key']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(TrackingUser)
class TrackingUserAdmin(admin.ModelAdmin):
    list_display = ['external_id', 'account', 'first_seen_at', 'last_seen_at']
    list_filter = ['account']
    search_fields = ['external_id', 'anonymous_id']
    readonly_fields = ['id', 'first_seen_at', 'last_seen_at']


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['event_type', 'account', 'user', 'timestamp', 'received_at']
    list_filter = ['event_type', 'account']
    search_fields = ['event_type', 'idempotency_key']
    readonly_fields = ['id', 'received_at']
    date_hierarchy = 'timestamp'


@admin.register(Segment)
class SegmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'account', 'is_active', 'member_count', 'last_computed_at']
    list_filter = ['is_active', 'account']
    search_fields = ['name', 'description']
    readonly_fields = ['id', 'created_at', 'updated_at', 'last_computed_at']


@admin.register(Integration)
class IntegrationAdmin(admin.ModelAdmin):
    list_display = ['name', 'platform', 'account', 'status', 'last_sync_at']
    list_filter = ['platform', 'status', 'account']
    search_fields = ['name']
    readonly_fields = ['id', 'created_at', 'updated_at', 'last_sync_at']


@admin.register(SegmentMembership)
class SegmentMembershipAdmin(admin.ModelAdmin):
    list_display = ['segment', 'user', 'export_status', 'added_at']
    list_filter = ['export_status', 'segment']
    readonly_fields = ['id', 'added_at', 'updated_at']


@admin.register(SegmentExport)
class SegmentExportAdmin(admin.ModelAdmin):
    list_display = ['id', 'segment', 'integration', 'status', 'user_count', 'created_at']
    list_filter = ['status', 'integration__platform']
    readonly_fields = ['id', 'created_at', 'started_at', 'completed_at']

