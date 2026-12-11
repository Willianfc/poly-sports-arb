"""Common HTTP client utilities for all modules.

Provides consistent HTTP request handling with retries, timeouts,
and rate limiting across all data sources.
"""

import time
from typing import Any, Dict, Optional

import requests


class HTTPClient:
    """Simple HTTP client with retry logic.
    
    Provides consistent request handling for all API clients.
    """
    
    def __init__(
        self,
        base_url: str = "",
        timeout: int = 15,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        headers: Optional[Dict[str, str]] = None
    ):
        """Initialize HTTP client.
        
        Args:
            base_url: Base URL for all requests
            timeout: Request timeout in seconds
            max_retries: Maximum number of retries on failure
            retry_delay: Delay between retries in seconds
            headers: Default headers to include in all requests
        """
        self.base_url = base_url.rstrip("/") if base_url else ""
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.session = requests.Session()
        
        if headers:
            self.session.headers.update(headers)
    
    def get(
        self,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> requests.Response:
        """Make a GET request with retry logic.
        
        Args:
            path: URL path (appended to base_url if set)
            params: Query parameters
            headers: Additional headers
            **kwargs: Additional arguments for requests
            
        Returns:
            Response object
            
        Raises:
            requests.RequestException: If all retries fail
        """
        url = f"{self.base_url}/{path.lstrip('/')}" if self.base_url else path
        
        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=self.timeout,
                    **kwargs
                )
                response.raise_for_status()
                return response
            except requests.RequestException as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
        
        raise last_error
    
    def post(
        self,
        path: str,
        json: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> requests.Response:
        """Make a POST request with retry logic.
        
        Args:
            path: URL path
            json: JSON body
            data: Form data
            headers: Additional headers
            **kwargs: Additional arguments
            
        Returns:
            Response object
        """
        url = f"{self.base_url}/{path.lstrip('/')}" if self.base_url else path
        
        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = self.session.post(
                    url,
                    json=json,
                    data=data,
                    headers=headers,
                    timeout=self.timeout,
                    **kwargs
                )
                response.raise_for_status()
                return response
            except requests.RequestException as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
        
        raise last_error
    
    def close(self) -> None:
        """Close the HTTP session."""
        self.session.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
