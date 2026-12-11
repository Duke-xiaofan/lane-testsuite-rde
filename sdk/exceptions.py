class HaiSDKError(Exception):
    """Base exception for Hai SDK errors."""


class HaiAuthError(HaiSDKError):
    """Authentication or token refresh failed."""


class HaiAPIError(HaiSDKError):
    """API request failed."""

    def __init__(self, message, status_code=None, response_text=None):
        super().__init__(message)
        self.status_code = status_code
        self.response_text = response_text
