"""
Plain-Python REST client for CertifyMe — no Odoo dependencies here so it
stays trivially unit-testable. Ported from openedx-certifyme's api.py,
where this contract was confirmed against real, successful live calls:
regional endpoint, raw-token auth (no Bearer prefix), template_ID as a
JSON int, ~20s real response time.
"""

import logging

import requests

_logger = logging.getLogger(__name__)

SERVERS = {
    "apac": "https://apac.platform.certifyme.dev/api/v2/credential",
    "eu2": "https://eu2.certifyme.org/api/v2/credential",
    "us1": "https://us1.certifyme.org/api/v2/credential",
    "butterfly": "https://butterfly.certifyme.org/api/v2/credential",
}
DEFAULT_SERVER = "apac"


class CertifyMeAPIError(Exception):
    def __init__(self, message, status_code=None, response_body=None):
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body


class CertifyMeAuthenticationError(CertifyMeAPIError):
    """401/403 — bad API token. Not retryable."""


class CertifyMeClient:
    def __init__(self, server, api_token, timeout=30):
        if not api_token:
            raise CertifyMeAPIError("CertifyMe API token is required.")
        self.url = SERVERS.get(server, SERVERS[DEFAULT_SERVER])
        self.timeout = timeout
        self.api_token = api_token

    def issue_credential(self, *, name, email, template_id, text=""):
        try:
            template_id = int(template_id)
        except (TypeError, ValueError):
            pass

        payload = {
            "name": name,
            "email": email,
            "template_ID": template_id,
            "text": text or "",
            "verify_mode": "None",
        }
        headers = {
            "Authorization": self.api_token,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        _logger.info("CertifyMe API request starting: POST %s", self.url)
        try:
            response = requests.post(self.url, json=payload, headers=headers, timeout=self.timeout)
        except requests.exceptions.RequestException as exc:
            raise CertifyMeAPIError(f"Could not reach CertifyMe API: {exc}") from exc

        _logger.info("CertifyMe API request finished: %s -> HTTP %s", self.url, response.status_code)
        try:
            body = response.json()
        except ValueError:
            body = {"raw": response.text}

        if response.status_code in (401, 403):
            raise CertifyMeAuthenticationError(
                "CertifyMe API rejected the configured API token.",
                status_code=response.status_code,
                response_body=body,
            )
        if response.status_code >= 400:
            raise CertifyMeAPIError(
                f"CertifyMe API returned HTTP {response.status_code}.",
                status_code=response.status_code,
                response_body=body,
            )
        return body
