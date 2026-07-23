"""
Audience segment API views.

Provides CRUD operations for segments and membership queries.

PERFORMANCE WARNING: These views have intentional N+1 query issues!
Candidates should identify and fix them.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db.models import Count
import logging

from cdp.domains.models import Account, Segment, SegmentMembership
from cdp.audience.engine import refresh_segment

logger = logging.getLogger(__name__)


class SegmentListView(APIView):
    """
    GET /api/audience/segments/?api_key=xxx
    
    List all segments for an account.
    
    N+1 QUERY PROBLEM: Each segment fetches related data separately!
    TODO for candidates: Optimize with select_related/prefetch_related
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
        
        # N+1 PROBLEM: Loading segments without related data
        segments = Segment.objects.filter(account=account).annotate(
            membership_count=Count('memberships')
        )
        
        
        segment_data = []
        for segment in segments:
            
            membership_count = segment.memberships.count()
            
            segment_data.append({
                'id': str(segment.id),
                'name': segment.name,
                'description': segment.description,
                'is_active': segment.is_active,
                'member_count': segment.membership_count,
                'last_computed_at': segment.last_computed_at.isoformat() if segment.last_computed_at else None,
                'created_at': segment.created_at.isoformat(),
            })
        
        return Response({'segments': segment_data})
    
    def post(self, request):
        """
        Create a new segment.
        
        TODO for candidates: Add proper validation
        """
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
        
        # TODO: Add proper schema validation
        segment = Segment.objects.create(
            account=account,
            name=request.data.get('name'),
            description=request.data.get('description', ''),
            filters=request.data.get('filters', {}),
            is_active=request.data.get('is_active', True)
        )
        
        return Response({
            'id': str(segment.id),
            'name': segment.name,
        }, status=status.HTTP_201_CREATED)


class SegmentDetailView(APIView):
    """
    GET/PUT/DELETE /api/audience/segments/<id>/?api_key=xxx
    """
    
    def get(self, request, segment_id):
        api_key = request.query_params.get('api_key')
        account = self._get_account(api_key)
        if isinstance(account, Response):
            return account
        
        segment = get_object_or_404(Segment, id=segment_id, account=account)
        
        return Response({
            'id': str(segment.id),
            'name': segment.name,
            'description': segment.description,
            'filters': segment.filters,
            'is_active': segment.is_active,
            'member_count': segment.member_count,
            'last_computed_at': segment.last_computed_at.isoformat() if segment.last_computed_at else None,
        })
    
    def _get_account(self, api_key):
        """Helper to authenticate and get account."""
        if not api_key:
            return Response(
                {'error': 'api_key is required'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        try:
            return Account.objects.get(api_key=api_key)
        except Account.DoesNotExist:
            return Response(
                {'error': 'Invalid API key'},
                status=status.HTTP_401_UNAUTHORIZED
            )


class SegmentRefreshView(APIView):
    """
    POST /api/audience/segments/<id>/refresh/?api_key=xxx
    
    Trigger segment membership recalculation.
    
    TODO for candidates:
    - Add async processing with Celery
    - Implement proper job tracking
    - Add rate limiting
    """
    
    def post(self, request, segment_id):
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
        
        segment = get_object_or_404(Segment, id=segment_id, account=account)
        
        # TODO: Move to async Celery task
        # This blocks the request - bad for production!
        results = refresh_segment(str(segment_id))
        
        return Response(results)


class SegmentMembershipView(APIView):
    """
    GET /api/audience/segments/<id>/members/?api_key=xxx
    
    List users in a segment.
    
    PAGINATION WARNING: No pagination implemented!
    This will fail for large segments.
    """
    
    def get(self, request, segment_id):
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
        
        segment = get_object_or_404(Segment, id=segment_id, account=account)
        
        # N+1 PROBLEM: Not using select_related for user data
        memberships = SegmentMembership.objects.filter(segment=segment)
        
        # TODO: Add pagination!
        members = []
        for membership in memberships:
            # N+1 query on user!
            user = membership.user
            members.append({
                'user_id': str(user.id),
                'external_id': user.external_id,
                'added_at': membership.added_at.isoformat(),
                'export_status': membership.export_status,
            })
        
        return Response({
            'segment_id': str(segment_id),
            'total_members': len(members),
            'members': members  # TODO: This could be huge!
        })

