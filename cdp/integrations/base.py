"""
Base integration client with retry logic.

All platform integrations (Facebook, Google Ads, etc.) inherit from this.

INTENTIONAL GAPS for mid-level candidates:
1. Retry logic incomplete - no exponential backoff with jitter
2. Rate limiting not implemented properly
3. No circuit breaker pattern
4. Missing proper error classification (retryable vs non-retryable)
5. No timeout configuration
"""
import requests
import time
import random
import logging
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class IntegrationError(Exception):
    """Base exception for integration errors."""
    pass


class RateLimitError(IntegrationError):
    """Raised when hitting rate limits."""
    def __init__(self, retry_after: Optional[int] = None):
        self.retry_after = retry_after
        super().__init__(f"Rate limit exceeded. Retry after {retry_after}s")


class AuthenticationError(IntegrationError):
    """Raised when authentication fails."""
    pass


class BaseIntegrationClient(ABC):
    """
    Base class for all external platform integrations.
    
    Provides:
    - HTTP request handling
    - Basic retry logic (INCOMPLETE)
    - Error handling
    - Rate limiting (STUB)
    
    TODO for candidates:
    - Implement exponential backoff with jitter
    - Add proper rate limiting per integration
    - Implement circuit breaker
    - Add request/response logging
    - Handle timeouts properly
    """
    
    def __init__(self, credentials: Dict[str, Any], config: Optional[Dict] = None):
        self.credentials = credentials
        self.config = config or {}
        self.session = requests.Session()
        self._setup_session()
    
    def _setup_session(self):
        """Setup HTTP session with defaults."""
        self.session.headers.update({
            'User-Agent': 'CDP-Platform/1.0',
            'Content-Type': 'application/json',
        })
    
    @abstractmethod
    def get_platform_name(self) -> str:
        """Return the platform name (e.g., 'facebook', 'google_ads')."""
        pass
    
    @abstractmethod
    def create_audience(self, name: str, description: str) -> str:
        """
        Create an audience on the external platform.
        
        Returns:
            External audience ID
        """
        pass
    
    @abstractmethod
    def add_users_to_audience(self, audience_id: str, user_ids: List[str]) -> Dict:
        """
        Add users to an audience.
        
        Args:
            audience_id: External audience ID
            user_ids: List of user identifiers (emails, phone numbers, etc.)
        
        Returns:
            Dict with success/failure counts
        """
        pass
    
    @abstractmethod
    def remove_users_from_audience(self, audience_id: str, user_ids: List[str]) -> Dict:
        """Remove users from an audience."""
        pass
    
    def request_with_retry(
        self,
        method: str,
        url: str,
        max_retries: int = 3,
        **kwargs
    ) -> requests.Response:
        """
        Make HTTP request with retry logic.
        
        INCOMPLETE IMPLEMENTATION:
        - Uses simple linear retry (should be exponential backoff)
        - No jitter to prevent thundering herd
        - Doesn't respect Retry-After headers properly
        - Missing timeout configuration
        - No distinction between retryable/non-retryable errors
        
        TODO for candidates: Implement proper retry strategy with:
        1. Exponential backoff: wait = base * (2 ** attempt)
        2. Jitter: add randomness to prevent synchronized retries
        3. Respect rate limit headers (Retry-After, X-RateLimit-Reset)
        4. Classify errors (5xx retryable, 4xx usually not)
        5. Circuit breaker to fail fast when service is down
        """
        last_error = None
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Request attempt {attempt + 1}/{max_retries}: {method} {url}")
                
                # TODO: Add timeout configuration
                response = self.session.request(method, url, **kwargs)
                
                # Handle rate limiting
                if response.status_code == 429:
                    retry_after = self._get_retry_after(response)
                    logger.warning(f"Rate limited. Retry after {retry_after}s")
                    
                    if attempt < max_retries - 1:
                        self._sleep_before_retry(attempt, minimum_delay=retry_after)
                        continue
                    else:
                        raise RateLimitError(retry_after)
                
                # Handle server errors (5xx)
                if response.status_code >= 500:
                    logger.warning(f"Server error: {response.status_code}")
                    
                    if attempt < max_retries - 1:
                        self._sleep_before_retry(attempt)
                        continue
                    else:
                        response.raise_for_status()
                
                # Handle client errors (4xx) - usually don't retry
                if response.status_code >= 400:
                    if response.status_code == 401:
                        raise AuthenticationError("Invalid credentials")
                    response.raise_for_status()
                
                # Success!
                return response
                
            except requests.exceptions.RequestException as e:
                logger.error(f"Request failed: {e}")
                last_error = e
                
                # TODO: Classify exception types
                # - Timeout: retryable
                # - Connection error: retryable
                # - SSL error: not retryable
                
                if attempt < max_retries - 1:
                    self._sleep_before_retry(attempt)
                    continue
        
        # All retries exhausted
        raise IntegrationError(f"Request failed after {max_retries} attempts: {last_error}")

    def _get_backoff_delay(
        self,
        attempt: int,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        minimum_delay: Optional[float] = None
    ) -> float:
        """Calculate capped exponential backoff delay with jitter."""
        delay = base_delay * (2 ** attempt) + random.uniform(0, 0.5)
        if minimum_delay is not None:
            delay = max(delay, minimum_delay)
        return min(delay, max_delay)

    def _sleep_before_retry(self, attempt: int, minimum_delay: Optional[float] = None):
        delay = self._get_backoff_delay(attempt, minimum_delay=minimum_delay)
        logger.info(f"Retrying in {delay:.2f}s")
        time.sleep(delay)
    
    def _get_retry_after(self, response: requests.Response) -> int:
        """
        Extract retry-after value from response.
        
        TODO: Handle both integer and HTTP-date formats
        """
        retry_after = response.headers.get('Retry-After', '60')
        try:
            return int(retry_after)
        except ValueError:
            # TODO: Parse HTTP-date format
            return 60
    
    def _should_retry(self, status_code: int) -> bool:
        """
        Determine if a status code should trigger a retry.
        
        TODO: Make this more sophisticated
        - 429: Rate limit (yes, with backoff)
        - 5xx: Server error (yes)
        - 408: Timeout (yes)
        - 401: Auth error (no, fix credentials first)
        - 400: Bad request (no, fix request first)
        """
        return status_code >= 500 or status_code == 429


class RateLimiter:
    """
    Simple rate limiter (INCOMPLETE).
    
    TODO for candidates:
    - Implement token bucket or sliding window algorithm
    - Support per-integration limits
    - Use Redis for distributed rate limiting
    - Handle burst traffic properly
    """
    
    def __init__(self, requests_per_hour: int):
        self.requests_per_hour = requests_per_hour
        self.requests = []
    
    def can_make_request(self) -> bool:
        """
        Check if request is allowed under rate limit.
        
        STUB: This doesn't actually work correctly!
        Candidates should implement proper rate limiting.
        """
        # TODO: Implement actual rate limiting logic
        logger.warning("Rate limiting not implemented")
        return True
    
    def record_request(self):
        """Record that a request was made."""
        # TODO: Implement request tracking
        pass

