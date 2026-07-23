"""
Facebook Ads integration client.

Syncs audience segments to Facebook Custom Audiences.

MID-LEVEL CHALLENGES:
- Implement proper exponential backoff
- Handle Facebook's specific rate limits
- Support hashed PII (SHA256 emails, phone numbers)
- Implement batch user operations efficiently
- Add idempotency for retries
"""
from typing import List, Dict, Any
import hashlib
import logging

from .base import BaseIntegrationClient, IntegrationError, RateLimitError

logger = logging.getLogger(__name__)


class FacebookAdsClient(BaseIntegrationClient):
    """
    Facebook Marketing API client for Custom Audiences.
    
    Docs: https://developers.facebook.com/docs/marketing-api/audiences
    
    TODO for candidates:
    - Implement proper OAuth token refresh
    - Add support for batching (Facebook supports up to 10k users per request)
    - Handle user schema (EMAIL, PHONE, MADID, etc.)
    - Implement proper error handling per Facebook's error codes
    - Add data normalization (lowercase, trim whitespace, etc.)
    """
    
    BASE_URL = 'https://graph.facebook.com/v18.0'
    
    def get_platform_name(self) -> str:
        return 'facebook'
    
    def _get_access_token(self) -> str:
        """
        Get Facebook access token from credentials.
        
        TODO: Implement token refresh logic
        """
        token = self.credentials.get('access_token')
        if not token:
            raise AuthenticationError("Missing Facebook access token")
        return token
    
    def _get_ad_account_id(self) -> str:
        """Get Ad Account ID from credentials."""
        account_id = self.credentials.get('ad_account_id')
        if not account_id:
            raise IntegrationError("Missing Facebook ad_account_id")
        return account_id
    
    def create_audience(self, name: str, description: str) -> str:
        """
        Create a Facebook Custom Audience.
        
        API: POST /{ad_account_id}/customaudiences
        
        TODO for candidates:
        - Add proper error handling
        - Support different audience types (customer_list, website, app, etc.)
        - Handle existing audience conflicts
        """
        ad_account_id = self._get_ad_account_id()
        access_token = self._get_access_token()
        
        url = f"{self.BASE_URL}/act_{ad_account_id}/customaudiences"
        
        payload = {
            'name': name,
            'description': description,
            'subtype': 'CUSTOM',
            'customer_file_source': 'USER_PROVIDED_ONLY',
            'access_token': access_token,
        }
        
        try:
            response = self.request_with_retry('POST', url, json=payload)
            data = response.json()
            
            audience_id = data.get('id')
            if not audience_id:
                raise IntegrationError(f"Failed to create audience: {data}")
            
            logger.info(f"Created Facebook audience: {audience_id}")
            return audience_id
            
        except Exception as e:
            logger.error(f"Failed to create Facebook audience: {e}")
            raise IntegrationError(f"Facebook API error: {e}")
    
    def add_users_to_audience(self, audience_id: str, user_emails: List[str]) -> Dict:
        """
        Add users to a Facebook Custom Audience.
        
        API: POST /{custom_audience_id}/users
        
        CRITICAL GAPS for candidates:
        1. Users must be hashed (SHA256) before sending
        2. Emails must be normalized (lowercase, trim)
        3. Should batch users (Facebook supports 10k per request)
        4. Need to handle partial failures
        5. Should implement idempotency
        
        Current implementation is INCOMPLETE and INSECURE!
        """
        access_token = self._get_access_token()
        
        url = f"{self.BASE_URL}/{audience_id}/users"
        
        # TODO: Hash and normalize emails!
        # Facebook requires SHA256 hashed, normalized emails
        # This is a CRITICAL security requirement
        
        # WRONG: Sending plaintext emails (candidates must fix!)
        hashed_emails = self._hash_emails(user_emails)  # This function is incomplete!
        
        payload = {
            'payload': {
                'schema': ['EMAIL'],  # TODO: Support multiple schemas (PHONE, MADID, etc.)
                'data': [[email] for email in hashed_emails],
            },
            'access_token': access_token,
        }
        
        # TODO: Implement batching for large user lists
        # Facebook supports up to 10,000 users per request
        if len(user_emails) > 10000:
            logger.warning(f"User list too large ({len(user_emails)}). Should batch!")
            # Candidates should implement batching logic here
        
        try:
            response = self.request_with_retry('POST', url, json=payload)
            data = response.json()
            
            # Handle response
            num_received = data.get('num_received', 0)
            num_invalid = data.get('num_invalid_entries', 0)
            
            return {
                'success_count': num_received - num_invalid,
                'failure_count': num_invalid,
                'total': len(user_emails),
            }
            
        except RateLimitError as e:
            # TODO: Handle rate limiting properly
            # Facebook has strict rate limits - should back off exponentially
            logger.error(f"Facebook rate limit hit: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to add users to Facebook audience: {e}")
            raise IntegrationError(f"Facebook API error: {e}")
    
    def remove_users_from_audience(self, audience_id: str, user_emails: List[str]) -> Dict:
        """
        Remove users from a Facebook Custom Audience.
        
        Similar to add_users_to_audience but uses DELETE operation.
        
        TODO: Implement this (similar pattern to add_users)
        """
        # TODO for candidates: Implement user removal
        logger.warning("Facebook user removal not implemented")
        return {
            'success_count': 0,
            'failure_count': len(user_emails),
            'total': len(user_emails),
        }
    
    def _hash_emails(self, emails: List[str]) -> List[str]:
        """
        Hash and normalize emails for Facebook.
        
        INCOMPLETE IMPLEMENTATION!
        
        Facebook requirements:
        1. Lowercase the email
        2. Trim whitespace
        3. SHA256 hash
        4. Return hex digest
        
        TODO for candidates: Implement proper normalization
        """
        hashed = []
        for email in emails:
            # TODO: Add proper normalization!
            # Should: lowercase, trim, remove dots from gmail, etc.
            
            # WRONG: Just hashing without normalization
            normalized = email.strip().lower()  # Incomplete!
            hashed_value = hashlib.sha256(normalized.encode()).hexdigest()
            hashed.append(hashed_value)
        
        return hashed
    
    def get_audience_size(self, audience_id: str) -> int:
        """
        Get the current size of an audience.
        
        API: GET /{custom_audience_id}?fields=approximate_count
        
        TODO: Implement this for monitoring
        """
        # TODO for candidates: Implement audience size checking
        return 0

