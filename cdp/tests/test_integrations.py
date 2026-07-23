"""
Tests for integration clients and retry logic.

TODO for candidates: Test your retry and backoff implementation.
"""
import hashlib

from cdp.integrations.google_ads import GoogleAdsClient
import pytest
from unittest.mock import Mock, patch
import requests
from requests.exceptions import Timeout

from cdp.integrations.base import (
    BaseIntegrationClient, IntegrationError, RateLimitError, AuthenticationError
)
from cdp.integrations.facebook import FacebookAdsClient


class TestIntegrationClient(BaseIntegrationClient):
    def get_platform_name(self):
        return 'test'

    def create_audience(self, name: str, description: str) -> str:
        return 'audience-id'

    def add_users_to_audience(self, audience_id: str, user_ids):
        return {}

    def remove_users_from_audience(self, audience_id: str, user_ids):
        return {}


@pytest.mark.django_db
class TestRetryLogic:
    """
    Test exponential backoff with jitter.
    
    TODO for candidates: These tests verify your retry implementation!
    """
    
    def test_exponential_backoff_timing(self):
        """
        Test that retry delays increase exponentially.
        
        Expected delays (with no jitter):
        - Attempt 1: ~1s
        - Attempt 2: ~2s
        - Attempt 3: ~4s
        - Attempt 4: ~8s
        
        TODO: Mock time.sleep and verify delays.
        """
        client = TestIntegrationClient(credentials={})
        response_500 = Mock(status_code=500)
        response_500.raise_for_status.side_effect = requests.exceptions.HTTPError()
        response_200 = Mock(status_code=200)
        client.session.request = Mock(
            side_effect=[response_500, response_500, response_500, response_200]
        )

        with patch('cdp.integrations.base.random.uniform', return_value=0):
            with patch('cdp.integrations.base.time.sleep') as sleep:
                client.request_with_retry('GET', 'https://example.com', max_retries=4)

        assert [call.args[0] for call in sleep.call_args_list] == [1, 2, 4]
    
    def test_jitter_prevents_synchronized_retries(self):
        """
        Test that jitter randomizes wait times.
        
        Multiple clients retrying should have different wait times.
        
        TODO: Run retry multiple times, verify waits differ.
        """
        client = TestIntegrationClient(credentials={})

        with patch('cdp.integrations.base.random.uniform', side_effect=[0.1, 0.4]):
            first_delay = client._get_backoff_delay(0)
            second_delay = client._get_backoff_delay(0)

        assert first_delay == 1.1
        assert second_delay == 1.4
        assert first_delay != second_delay
    
    def test_respects_retry_after_header(self):
        """
        Test that Retry-After header is respected.
        
        If API returns 429 with Retry-After: 10, should wait 10 seconds.
        
        TODO: Mock response with Retry-After header.
        """
        client = TestIntegrationClient(credentials={})
        response_429 = Mock(status_code=429)
        response_429.headers = {'Retry-After': '10'}
        response_200 = Mock(status_code=200)
        client.session.request = Mock(side_effect=[response_429, response_200])

        with patch('cdp.integrations.base.random.uniform', return_value=0):
            with patch('cdp.integrations.base.time.sleep') as sleep:
                client.request_with_retry('GET', 'https://example.com')

        sleep.assert_called_once_with(10)
    
    def test_does_not_retry_auth_errors(self):
        """
        Test that 401 errors fail immediately without retry.
        
        Auth errors should not be retried - fix credentials first!
        
        TODO: Mock 401 response, verify no retries.
        """
        client = TestIntegrationClient(credentials={})
        response_401 = Mock(status_code=401)
        client.session.request = Mock(return_value=response_401)

        with patch('cdp.integrations.base.time.sleep') as sleep:
            with pytest.raises(AuthenticationError):
                client.request_with_retry('GET', 'https://example.com')

        assert client.session.request.call_count == 1
        sleep.assert_not_called()
    
    def test_retries_server_errors(self):
        """
        Test that 5xx errors trigger retries.
        
        Server errors are transient - should retry with backoff.
        
        TODO: Mock 500 response, verify retries.
        """
        client = TestIntegrationClient(credentials={})
        response_500 = Mock(status_code=500)
        response_500.raise_for_status.side_effect = requests.exceptions.HTTPError()
        response_200 = Mock(status_code=200)
        client.session.request = Mock(side_effect=[response_500, response_200])

        with patch('cdp.integrations.base.random.uniform', return_value=0):
            with patch('cdp.integrations.base.time.sleep') as sleep:
                response = client.request_with_retry('GET', 'https://example.com')

        assert response == response_200
        assert client.session.request.call_count == 2
        sleep.assert_called_once_with(1)

    def test_backoff_delay_is_capped(self):
        """
        Test that retry delay never exceeds 60 seconds.
        """
        client = TestIntegrationClient(credentials={})

        with patch('cdp.integrations.base.random.uniform', return_value=0.5):
            delay = client._get_backoff_delay(10)

        assert delay == 60
    
    def test_timeout_configuration(self):
        """
        Test that requests have configurable timeouts.
        
        TODO: Verify timeout parameter is passed to requests.
        """
        pass


@pytest.mark.django_db
class TestFacebookClient:
    """Tests for Facebook Ads integration."""
    
    def test_email_hashing(self):
        """
        Test that emails are hashed correctly for Facebook.
        
        Facebook requires SHA256 hash of lowercase, trimmed emails.
        
        TODO: Verify hashing implementation.
        """
        client = FacebookAdsClient(
            credentials={
                'access_token': 'fake_token',
                'ad_account_id': '123456'
            }
        )
        
        emails = ['Test@Example.com', ' user@test.com ']
        hashed = client._hash_emails(emails)
        
        # TODO: Verify correct hashing
        # - Lowercase
        # - Trimmed
        # - SHA256
        pass
    
    def test_create_audience(self):
        """
        Test creating a Facebook Custom Audience.
        
        TODO: Mock Facebook API, verify request.
        """
        pass
    
    def test_add_users_batching(self):
        """
        Test that large user lists are batched correctly.
        
        Facebook supports 10k users per request - test batching logic.
        
        TODO: Test with 15k users, verify 2 batches sent.
        """
        pass


@pytest.mark.django_db
class TestRateLimiting:
    """
    Tests for distributed rate limiting.
    
    TODO for candidates: Test your Redis-based rate limiter!
    """
    
    def test_rate_limit_enforced(self):
        """
        Test that rate limits are enforced correctly.
        
        TODO: Set limit to 10/hour, make 15 requests, verify 5 blocked.
        """
        pass
    
    def test_distributed_coordination(self):
        """
        Test that multiple workers respect shared rate limit.
        
        TODO: Simulate 2 workers, verify total requests <= limit.
        """
        pass
    
    def test_per_integration_limits(self):
        """
        Test that each integration has its own rate limit.
        
        Facebook: 100/hr, Google: 50/hr - independent limits.
        
        TODO: Verify limits are independent.
        """
        pass



@pytest.mark.django_db
class TestGoogleAdsClient:
    """Tests for Google Ads integration."""

    def setup_method(self):
        self.client = GoogleAdsClient(
            credentials={
                "access_token": "fake_token",
                "customer_id": "123456",
                "developer_token": "dev_token",
            }
        )

    def test_email_hashing(self):
        """Test SHA256 hashing of normalized emails."""

        emails = [
            "Test@Example.com",
            " user@test.com "
        ]

        hashed = self.client._hash_emails(emails)

        expected = [
            hashlib.sha256("test@example.com".encode()).hexdigest(),
            hashlib.sha256("user@test.com".encode()).hexdigest(),
        ]

        assert hashed == expected

    def test_create_audience(self):
        """Test successful audience creation."""

        mock_response = Mock()
        mock_response.json.return_value = {
            "results": [
                {
                    "resourceName": "customers/123456/userLists/999"
                }
            ]
        }

        with patch.object(
            self.client,
            "request_with_retry",
            return_value=mock_response,
        ) as mock_request:

            audience_id = self.client.create_audience(
                "Test Audience",
                "Testing"
            )

            assert audience_id == "customers/123456/userLists/999"
            mock_request.assert_called_once()

    def test_add_users_to_audience(self):
        """Test adding users to Google Ads audience."""

        create_job_response = Mock()
        create_job_response.json.return_value = {
            "resourceName": "customers/123456/offlineUserDataJobs/111"
        }

        success_response = Mock()
        success_response.json.return_value = {}

        with patch.object(
            self.client,
            "request_with_retry",
            side_effect=[
                create_job_response,
                success_response,
                success_response,
            ],
        ) as mock_request:

            result = self.client.add_users_to_audience(
                "customers/123456/userLists/999",
                [
                    "user1@test.com",
                    "user2@test.com",
                ],
            )

            assert result["success_count"] == 2
            assert result["failure_count"] == 0
            assert result["total"] == 2
            assert result["status"] == "pending"

            assert mock_request.call_count == 3

    def test_create_audience_api_error(self):
        """Test API failure while creating audience."""

        with patch.object(
            self.client,
            "request_with_retry",
            side_effect=IntegrationError("API Error"),
        ):

            with pytest.raises(IntegrationError):
                self.client.create_audience(
                    "Test Audience",
                    "Testing",
                )