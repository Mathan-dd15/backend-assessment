"""
Audience Segment Engine - Core logic for building user segments.

This module evaluates segment rules and determines which users belong to each segment.
It's the heart of the CDP's audience targeting capabilities.

MID-LEVEL CHALLENGES:
1. Implement time-windowed segment rules (e.g., "users who purchased in last 30 days")
2. Handle complex filter logic (AND/OR combinations)
3. Optimize queries for large datasets (millions of events)
4. Support incremental updates (delta computation)
5. Add proper caching strategy

INTENTIONAL GAPS for candidates to fill:
- Time-window filtering incomplete
- No support for property-based filtering
- Missing query optimization
- No caching layer
"""
from django.db.models import Q, Count, Max
from django.utils import timezone
from datetime import timedelta
from typing import List, Dict, Any, Set
import logging

from cdp.domains.models import Segment, TrackingUser, Event, SegmentMembership

logger = logging.getLogger(__name__)


class SegmentEngine:
    """
    Evaluates segment filter rules and computes user memberships.
    
    Filter Rule Schema (example):
    {
        "rules": [
            {
                "type": "event",
                "event_type": "purchase",
                "timeframe": {"value": 30, "unit": "days"},
                "operator": "exists",
                "count": {"operator": ">=", "value": 1}
            },
            {
                "type": "property",
                "property": "email_verified",
                "operator": "equals",
                "value": true
            }
        ],
        "logic": "AND"  # or "OR"
    }
    """
    
    def __init__(self, segment: Segment):
        self.segment = segment
        self.account = segment.account
        
    def compute_membership(self) -> Set[str]:
        """
        Compute which users belong to this segment.
        
        Returns:
            Set of user IDs that match the segment criteria.
            
        TODO for candidates:
        - Implement complete filter evaluation
        - Optimize for large datasets
        - Add proper error handling
        - Support incremental computation
        """
        filters = self.segment.filters
        rules = filters.get('rules', [])
        logic = filters.get('logic', 'AND')
        
        if not rules:
            return set()
        
        # Start with all users (INEFFICIENT - candidates should optimize)
        candidate_users = TrackingUser.objects.filter(account=self.account)
        
        matching_user_ids = set()
        
        if logic == 'AND':
            # All rules must match
            matching_user_ids = self._evaluate_and_logic(rules, candidate_users)
        elif logic == 'OR':
            # Any rule can match
            matching_user_ids = self._evaluate_or_logic(rules, candidate_users)
        else:
            logger.error(f"Unknown logic operator: {logic}")
            return set()
        
        return matching_user_ids
    
    def _evaluate_and_logic(self, rules: List[Dict], users) -> Set[str]:
        """
        Evaluate rules with AND logic.
        All rules must be satisfied.
        
        TODO: Optimize to use query intersection rather than Python sets.
        """
        result_sets = []
        
        for rule in rules:
            rule_matches = self._evaluate_rule(rule, users)
            result_sets.append(rule_matches)
        
        # Intersection of all rule results
        if not result_sets:
            return set()
        
        result = result_sets[0]
        for rule_set in result_sets[1:]:
            result = result.intersection(rule_set)
        
        return result
    
    def _evaluate_or_logic(self, rules: List[Dict], users) -> Set[str]:
        """
        Evaluate rules with OR logic.
        Any rule can be satisfied.
        """
        result = set()
        
        for rule in rules:
            rule_matches = self._evaluate_rule(rule, users)
            result = result.union(rule_matches)
        
        return result
    
    def _evaluate_rule(self, rule: Dict, users) -> Set[str]:
        """
        Evaluate a single rule.
        
        INCOMPLETE IMPLEMENTATION - candidates must complete this!
        
        Current limitations:
        - Time windows not properly implemented
        - Property filtering missing
        - Count operators incomplete
        - No support for nested properties
        """
        rule_type = rule.get('type')
        
        if rule_type == 'event':
            return self._evaluate_event_rule(rule, users)
        elif rule_type == 'property':
            return self._evaluate_property_rule(rule, users)
        else:
            logger.warning(f"Unknown rule type: {rule_type}")
            return set()
    
    def _evaluate_event_rule(self, rule: Dict, users) -> Set[str]:
        """
        Evaluate event-based rules.
        
        Example: "Users who did 'purchase' event in last 30 days"
        
        CRITICAL TODO for candidates:
        - Implement proper time window filtering
        - Add count operators (at least N times, at most N times)
        - Optimize queries to avoid loading all events
        - Handle event property filtering (e.g., purchase amount > $100)
        """
        event_type = rule.get('event_type')
        operator = rule.get('operator', 'exists')
        timeframe = rule.get('timeframe')  # {"value": 30, "unit": "days"}
        count_filter = rule.get('count')  # {"operator": ">=", "value": 1}
        
        # Build base query
        event_query = Event.objects.filter(
            account=self.account,
            event_type=event_type
        )
        
        if timeframe:
            window_value = timeframe.get('value', 30)
            window_unit = timeframe.get('unit', 'days')

            try:
                window_value = int(window_value)
            except (TypeError, ValueError):
                logger.warning(f"Invalid timeframe value: {window_value}")
                return set()

            delta_by_unit = {
                'days': timedelta(days=window_value),
                'hours': timedelta(hours=window_value),
                'minutes': timedelta(minutes=window_value),
            }
            delta = delta_by_unit.get(window_unit)
            if delta is None:
                logger.warning(f"Unknown timeframe unit: {window_unit}")
                return set()

            cutoff = timezone.now() - delta
            
            event_query = event_query.filter(timestamp__gte=cutoff)
        
        # TODO: Implement event property filtering
        # e.g., filter by properties.amount > 100
        event_properties = rule.get('properties', {})
        if event_properties:
            # STUB: Candidates should implement JSON field filtering
            pass
        
        # Handle different operators
        if operator == 'exists':
            # User has at least one matching event
            matching_events = event_query.values_list('user_id', flat=True).distinct()
            return set(str(uid) for uid in matching_events if uid)
            
        elif operator == 'not_exists':
            # User has NO matching events
            # TODO: Implement this efficiently
            pass
            
        elif operator == 'count':
            # Count-based filtering (e.g., purchased at least 3 times)
            # TODO: Implement count operators properly
            if not count_filter:
                return set()
            
            count_op = count_filter.get('operator', '>=')
            count_value = count_filter.get('value', 1)
            
            # INEFFICIENT: This should use SQL aggregation
            user_counts = event_query.values('user_id').annotate(
                event_count=Count('id')
            )
            
            matching_users = []
            for item in user_counts:
                user_id = item['user_id']
                count = item['event_count']
                
                if self._compare_values(count, count_op, count_value):
                    matching_users.append(str(user_id))
            
            return set(matching_users)
        
        return set()
    
    def _evaluate_property_rule(self, rule: Dict, users) -> Set[str]:
        """
        Evaluate user property-based rules.
        
        Example: "Users where email_verified = true"
        
        TODO for candidates: Implement this!
        This should filter users based on their properties JSON field.
        """
        property_name = rule.get('property')
        operator = rule.get('operator', 'equals')
        value = rule.get('value')
        
        # STUB: Candidates need to implement JSON field querying
        # Should handle: equals, not_equals, contains, gt, lt, gte, lte, etc.
        
        logger.warning("Property filtering not implemented")
        return set()
    
    def _compare_values(self, actual: Any, operator: str, expected: Any) -> bool:
        """
        Compare values based on operator.
        
        TODO: Add more operators (contains, in, regex, etc.)
        """
        if operator == '==':
            return actual == expected
        elif operator == '>=':
            return actual >= expected
        elif operator == '>':
            return actual > expected
        elif operator == '<=':
            return actual <= expected
        elif operator == '<':
            return actual < expected
        elif operator == '!=':
            return actual != expected
        else:
            logger.warning(f"Unknown operator: {operator}")
            return False
    
    def sync_membership(self, user_ids: Set[str]) -> Dict[str, int]:
        """
        Sync computed membership to the database.
        
        This updates SegmentMembership table efficiently.
        
        TODO for candidates:
        - Make this idempotent for retries
        - Optimize bulk operations
        - Track deltas for incremental exports
        - Add proper transaction handling
        """
        current_members = set(
            SegmentMembership.objects.filter(segment=self.segment)
            .values_list('user_id', flat=True)
        )
        
        # Convert to UUID if needed
        user_ids_uuid = {uuid for uuid in user_ids}
        current_members_str = {str(uid) for uid in current_members}
        
        # Calculate additions and removals
        to_add = user_ids - current_members_str
        to_remove = current_members_str - user_ids
        
        added_count = 0
        removed_count = 0
        
        # Add new members
        # TODO: Use bulk_create for better performance
        for user_id in to_add:
            try:
                user = TrackingUser.objects.get(id=user_id, account=self.account)
                SegmentMembership.objects.create(
                    segment=self.segment,
                    user=user
                )
                added_count += 1
            except TrackingUser.DoesNotExist:
                logger.warning(f"User {user_id} not found")
                continue
        
        # Remove old members
        SegmentMembership.objects.filter(
            segment=self.segment,
            user_id__in=to_remove
        ).delete()
        removed_count = len(to_remove)
        
        # Update segment stats
        self.segment.member_count = len(user_ids)
        self.segment.last_computed_at = timezone.now()
        self.segment.save()
        
        return {
            'added': added_count,
            'removed': removed_count,
            'total': len(user_ids)
        }


def refresh_segment(segment_id: str) -> Dict[str, Any]:
    """
    Refresh a single segment's membership.
    
    This is typically called by a Celery task.
    
    TODO for candidates:
    - Add proper error handling
    - Implement retry logic
    - Add performance monitoring
    - Support incremental refresh
    """
    try:
        segment = Segment.objects.get(id=segment_id)
        
        if not segment.is_active:
            return {'status': 'skipped', 'reason': 'segment not active'}
        
        engine = SegmentEngine(segment)
        user_ids = engine.compute_membership()
        results = engine.sync_membership(user_ids)
        
        return {
            'status': 'success',
            'segment_id': str(segment_id),
            **results
        }
        
    except Segment.DoesNotExist:
        logger.error(f"Segment {segment_id} not found")
        return {'status': 'error', 'reason': 'segment not found'}
    except Exception as e:
        logger.error(f"Error refreshing segment {segment_id}: {e}")
        return {'status': 'error', 'reason': str(e)}

