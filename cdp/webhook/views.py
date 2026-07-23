"""
Webhook API for ingesting tracking events.

This endpoint receives high-volume event data from customer websites.
Must be performant and handle edge cases properly.

KNOWN ISSUES (for candidates to fix):
1. Missing proper schema validation
2. No rate limiting
3. Deduplication logic incomplete
4. Missing proper error handling
5. No request logging/correlation IDs
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from django.db import transaction
from pydantic import BaseModel, Field, ValidationError, field_validator
from datetime import datetime
from typing import Any, Optional
import uuid
import logging

from cdp.domains.models import Account, TrackingUser, Event

logger = logging.getLogger(__name__)

class EventPayload(BaseModel):
    event_type: str = Field(min_length=1, max_length=255)
    user_id: Optional[str] = Field(default=None, min_length=1, max_length=255)
    anonymous_id: Optional[str] = Field(default=None, min_length=1, max_length=255)
    timestamp: Optional[datetime] = None
    properties: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: Optional[str] = Field(default=None, min_length=1, max_length=255)

    @field_validator('event_type', 'user_id', 'anonymous_id', 'idempotency_key')
    @classmethod
    def strip_and_validate_string(cls, value):
        if value is None:
            return value

        stripped_value = value.strip()
        if not stripped_value:
            raise ValueError('must not be blank')

        return stripped_value


class EventIngestPayload(BaseModel):
    api_key: str = Field(min_length=1, max_length=255)
    events: list[EventPayload] = Field(min_length=1)

    @field_validator('api_key')
    @classmethod
    def strip_and_validate_api_key(cls, value):
        stripped_value = value.strip()
        if not stripped_value:
            raise ValueError('must not be blank')

        return stripped_value


def format_validation_errors(error: ValidationError):
    
    return [
        {
            'field': '.'.join(str(part) for part in item['loc']),
            'message': item['msg'],
        }
        for item in error.errors()
    ]


class EventIngestView(APIView):
    """
    POST /api/webhook/events
    
    Accepts tracking events from customer websites.
    
    Expected payload:
    {
        "api_key": "account_api_key",
        "events": [
            {
                "event_type": "page_view",
                "user_id": "user123",
                "anonymous_id": "anon_xyz",
                "timestamp": "2024-01-01T12:00:00Z",
                "properties": {
                    "page": "/home",
                    "referrer": "google.com"
                },
                "idempotency_key": "optional_unique_key"
            }
        ]
    }
    
    TODO for candidates:
    - Add proper request validation (Pydantic schema)
    - Implement complete deduplication logic
    - Add rate limiting per account
    - Handle batch processing efficiently
    - Add structured logging with correlation IDs
    """
    
    def post(self, request):
        try:
            data = EventIngestPayload.model_validate(request.data)
        except ValidationError as error:
            return Response(
                {
                    'error': 'Invalid request payload',
                    'details': format_validation_errors(error),
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Basic API key authentication
        api_key = data.api_key
        
        try:
            account = Account.objects.get(api_key=api_key)
        except Account.DoesNotExist:
            return Response(
                {'error': 'Invalid API key'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # TODO: Add rate limiting here!
        # Mid-level engineers should implement per-account rate limits
        
        # Process events (ISSUE: Not optimized for batch inserts)
        processed_count = 0
        failed_count = 0
        
        for event_data in data.events:
            try:
                event_type = event_data.event_type
                user_id = event_data.user_id
                anonymous_id = event_data.anonymous_id
                
                # Get or create user
                user = None
                if user_id:
                    user, _ = TrackingUser.objects.get_or_create(
                        account=account,
                        external_id=user_id,
                        defaults={'anonymous_id': anonymous_id}
                    )
                
                # Deduplication (INCOMPLETE IMPLEMENTATION)
                idempotency_key = event_data.idempotency_key
                if idempotency_key:
                    # TODO: This check is inefficient and has race conditions!
                    if Event.objects.filter(
                        account=account,
                        idempotency_key=idempotency_key
                    ).exists():
                        continue  # Skip duplicate
                
                # Create event
                event_timestamp = event_data.timestamp or timezone.now()
                if timezone.is_naive(event_timestamp):
                    event_timestamp = timezone.make_aware(event_timestamp)
                
                Event.objects.create(
                    account=account,
                    user=user,
                    event_type=event_type,
                    properties=event_data.properties,
                    timestamp=event_timestamp,
                    idempotency_key=idempotency_key
                )
                
                processed_count += 1
                
            except Exception as e:
                # TODO: Better error handling and logging
                logger.error(f"Failed to process event: {e}")
                failed_count += 1
                continue
        
        return Response({
            'success': True,
            'processed': processed_count,
            'failed': failed_count
        })


class EventBatchView(APIView):
    """
    Optimized batch event ingestion (for candidates to implement).
    
    TODO: Implement this using bulk_create for better performance.
    Should handle:
    - Bulk user lookups
    - Bulk event insertion
    - Proper transaction handling
    - Efficient deduplication
    """
    
    def post(self, request):
        return Response(
            {'error': 'Not implemented - TODO for mid-level candidates'},
            status=status.HTTP_501_NOT_IMPLEMENTED
        )


class EventStatsView(APIView):
    """
    Get event statistics for an account.
    
    WARNING: This view has N+1 query problems!
    Candidates should optimize the queries.
    """
    
    def get(self, request):
        api_key = request.query_params.get('api_key')
        if not api_key:
            return Response(
                {'error': 'api_key is required'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        try:
            account = Account.objects.get(api_key=api_key)
        except Account.DoesNotExist:
            return Response(
                {'error': 'Invalid API key'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # N+1 QUERY PROBLEM: Each event fetches its user separately!
        # TODO for candidates: Optimize this with select_related
        events = Event.objects.filter(account=account)[:100]
        
        event_stats = []
        for event in events:
            event_stats.append({
                'event_type': event.event_type,
                'user_id': event.user.external_id if event.user else None,  # N+1!
                'timestamp': event.timestamp.isoformat(),
            })
        
        return Response({
            'total_events': Event.objects.filter(account=account).count(),
            'recent_events': event_stats
        })

