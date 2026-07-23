"""
Google Ads integration client.

Syncs audience segments to Google Ads Customer Match.

MID-LEVEL CHALLENGES:
- Handle OAuth2 token refresh
- Implement proper retry with Google's specific rate limits
- Support batching and streaming operations
- Handle different user identifier types
- Add proper error classification
"""
from typing import List, Dict, Any
import hashlib
import logging

from .base import BaseIntegrationClient, IntegrationError, AuthenticationError

logger = logging.getLogger(__name__)


class GoogleAdsClient(BaseIntegrationClient):
    """
    Google Ads API client for Customer Match audiences.
    
    Docs: https://developers.google.com/google-ads/api/docs/remarketing/audience-types/customer-match
    
    TODO for candidates:
    - Implement OAuth2 token refresh flow
    - Add support for upload key types (CONTACT_INFO, CRM_ID, MOBILE_ADVERTISING_ID)
    - Handle consent and compliance requirements
    - Implement proper pagination for large lists
    - Add job status polling for async operations
    """
    
    BASE_URL = 'https://googleads.googleapis.com/v14'
    
    def get_platform_name(self) -> str:
        return 'google_ads'
    
    def _get_access_token(self) -> str:
        """
        Get Google Ads access token.
        
        TODO: Implement OAuth2 refresh token flow
        """
        token = self.credentials.get('access_token')
        if not token:
            raise AuthenticationError("Missing Google Ads access token")
        return token
    
    def _get_customer_id(self) -> str:
        """Get Google Ads customer ID."""
        customer_id = self.credentials.get('customer_id')
        if not customer_id:
            raise IntegrationError("Missing Google Ads customer_id")
        return customer_id
    
    def create_audience(self, name: str, description: str) -> str:
        """
        Create a Google Ads Customer Match User List.
        
        API: POST /customers/{customer_id}/userLists
        
        TODO for candidates:
        - Add membership lifecycle (membership_life_span)
        - Support different match types
        - Handle consent requirements
        """
        customer_id = self._get_customer_id()
        access_token = self._get_access_token()
        
        url = f"{self.BASE_URL}/customers/{customer_id}/userLists:mutate"
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'developer-token': self.credentials.get('developer_token'),
        }

        payload = {
            'operations': [
                {
                    'create': {
                        'name': name,
                        'description': description,
                        'membershipLifeSpan': self.config.get('membership_life_span', 540),
                        'crmBasedUserList': {
                            'uploadKeyType': 'CONTACT_INFO'
                        }
                    }
                }
            ]
        }

        try:
            response = self.request_with_retry('POST', url, headers=headers, json=payload)
            data = response.json()
            results = data.get('results', [])

            if not results or not results[0].get('resourceName'):
                raise IntegrationError(f"Failed to create Google Ads audience: {data}")

            audience_id = results[0]['resourceName']
            logger.info(f"Created Google Ads audience: {audience_id}")
            return audience_id

        except IntegrationError:
            raise
        except Exception as e:
            logger.error(f"Failed to create Google Ads audience: {e}")
            raise IntegrationError(f"Google Ads API error: {e}")
    
    def add_users_to_audience(self, audience_id: str, user_emails: List[str]) -> Dict:
        """
        Add users to a Google Ads Customer Match list.
        
        API: POST /customers/{customer_id}/offlineUserDataJobs
        
        CRITICAL GAPS:
        1. Uses offline user data jobs (async processing)
        2. Need to poll job status
        3. Emails must be hashed (SHA256)
        4. Must handle consent requirements
        5. Should batch operations
        
        TODO for candidates: Implement complete flow
        """
        customer_id = self._get_customer_id()
        access_token = self._get_access_token()
        headers = {
            'Authorization': f'Bearer {access_token}',
            'developer-token': self.credentials.get('developer_token'),
        }

        create_job_url = f"{self.BASE_URL}/customers/{customer_id}/offlineUserDataJobs:create"
        add_operations_url = f"{self.BASE_URL}/customers/{customer_id}/offlineUserDataJobs:addOperations"
        run_job_url = f"{self.BASE_URL}/customers/{customer_id}/offlineUserDataJobs:run"

        try:
            create_response = self.request_with_retry(
                'POST',
                create_job_url,
                headers=headers,
                json={
                    'job': {
                        'type': 'CUSTOMER_MATCH_USER_LIST',
                        'customerMatchUserListMetadata': {
                            'userList': audience_id
                        }
                    }
                }
            )
            create_data = create_response.json()
            job_resource_name = create_data.get('resourceName')

            if not job_resource_name:
                raise IntegrationError(f"Failed to create Google Ads user data job: {create_data}")

            hashed_emails = self._hash_emails(user_emails)
            operations = [
                {
                    'create': {
                        'userIdentifiers': [
                            {
                                'hashedEmail': hashed_email
                            }
                        ]
                    }
                }
                for hashed_email in hashed_emails
            ]

            if operations:
                self.request_with_retry(
                    'POST',
                    add_operations_url,
                    headers=headers,
                    json={
                        'resourceName': job_resource_name,
                        'operations': operations,
                        'enablePartialFailure': True,
                    }
                )

            self.request_with_retry(
                'POST',
                run_job_url,
                headers=headers,
                json={
                    'resourceName': job_resource_name
                }
            )

            return {
                'success_count': len(hashed_emails),
                'failure_count': len(user_emails) - len(hashed_emails),
                'total': len(user_emails),
                'status': 'pending',
                'job_resource_name': job_resource_name,
            }

        except IntegrationError:
            raise
        except Exception as e:
            logger.error(f"Failed to add users to Google Ads audience: {e}")
            raise IntegrationError(f"Google Ads API error: {e}")
    
    def remove_users_from_audience(self, audience_id: str, user_emails: List[str]) -> Dict:
        """
        Remove users from a Google Ads Customer Match list.
        
        TODO: Implement removal operation
        """
        logger.warning("Google Ads user removal not implemented")
        return {
            'success_count': 0,
            'failure_count': len(user_emails),
            'total': len(user_emails),
        }

    def _hash_emails(self, emails: List[str]) -> List[str]:
        """
        Normalize and SHA256 hash emails for Google Ads Customer Match.
        """
        hashed = []
        for email in emails:
            normalized = email.strip().lower()
            if not normalized:
                continue

            hashed.append(hashlib.sha256(normalized.encode()).hexdigest())

        return hashed

