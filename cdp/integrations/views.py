"""
Integration API views.

Provides CRUD for integrations and trigger sync operations.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
import logging

from cdp.domains.models import Account, Integration, Segment

logger = logging.getLogger(__name__)


class IntegrationListView(APIView):
    """
    GET/POST /api/integrations/?api_key=xxx
    
    List and create integrations.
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
        
        integrations = Integration.objects.filter(account=account)
        
        data = [{
            'id': str(integration.id),
            'platform': integration.platform,
            'name': integration.name,
            'status': integration.status,
            'last_sync_at': integration.last_sync_at.isoformat() if integration.last_sync_at else None,
        } for integration in integrations]
        
        return Response({'integrations': data})
    
    def post(self, request):
        """Create a new integration."""
        # TODO: Add proper validation
        api_key = request.data.get('api_key')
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
        
        integration = Integration.objects.create(
            account=account,
            platform=request.data.get('platform'),
            name=request.data.get('name'),
            credentials=request.data.get('credentials', {}),
            config=request.data.get('config', {}),
        )
        
        return Response({
            'id': str(integration.id),
            'platform': integration.platform,
            'name': integration.name,
        }, status=status.HTTP_201_CREATED)


class IntegrationSyncView(APIView):
    """
    POST /api/integrations/<id>/sync/<segment_id>/?api_key=xxx
    
    Trigger a segment sync to an integration.
    
    TODO for candidates:
    - Move to async Celery task
    - Add job tracking
    - Implement idempotency
    """
    
    def post(self, request, integration_id, segment_id):
        # TODO: Implement sync logic
        # This should trigger a Celery task
        
        return Response({
            'status': 'pending',
            'message': 'Sync job queued (TODO: implement)'
        })


class IntegrationTestView(APIView):
    """
    POST /api/integrations/<id>/test/?api_key=xxx
    
    Test integration credentials.
    """
    
    def post(self, request, integration_id):
        # TODO: Implement credential testing
        
        return Response({
            'status': 'success',
            'message': 'Credentials valid (TODO: implement actual test)'
        })

