"""
Integration client factory.

Creates the appropriate integration client based on platform type.
"""
from typing import Dict, Any
from .base import BaseIntegrationClient
from .facebook import FacebookAdsClient
from .google_ads import GoogleAdsClient


class UnsupportedPlatformError(Exception):
    """Raised when trying to create client for unsupported platform."""
    pass


def create_integration_client(
    platform: str,
    credentials: Dict[str, Any],
    config: Dict[str, Any] = None
) -> BaseIntegrationClient:
    """
    Factory function to create integration clients.
    
    Args:
        platform: Platform name ('facebook', 'google_ads', etc.)
        credentials: Platform-specific credentials
        config: Optional configuration
    
    Returns:
        Configured integration client
    
    Raises:
        UnsupportedPlatformError: If platform is not supported
    """
    clients = {
        'facebook': FacebookAdsClient,
        'google_ads': GoogleAdsClient,
        # TODO: Add more platforms (TikTok, LinkedIn, Twitter, etc.)
    }
    
    client_class = clients.get(platform)
    if not client_class:
        raise UnsupportedPlatformError(
            f"Platform '{platform}' not supported. "
            f"Available: {', '.join(clients.keys())}"
        )
    
    return client_class(credentials, config)

