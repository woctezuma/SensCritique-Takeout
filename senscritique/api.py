import json
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests

API_URL = 'https://apollo.senscritique.com/'
WEBSITE_URL = 'https://www.senscritique.com/'

HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:151.0) '
        'Gecko/20100101 Firefox/151.0'
    ),
    'Accept': '*/*',
    'Referer': WEBSITE_URL,
    'Origin': 'https://www.senscritique.com',
    'Content-Type': 'application/json',
}

RETRYABLE_STATUS_CODES = {429, 502, 503, 504}
MAX_ATTEMPTS = 5
BASE_RETRY_DELAY_SECONDS = 4
MIN_REQUEST_INTERVAL_SECONDS = 2
REQUEST_TIMEOUT_SECONDS = (5, 30)

_last_request_time = 0.0


def throttle():
    global _last_request_time
    elapsed = time.monotonic() - _last_request_time
    if elapsed < MIN_REQUEST_INTERVAL_SECONDS:
        time.sleep(MIN_REQUEST_INTERVAL_SECONDS - elapsed)
    _last_request_time = time.monotonic()


def _get_retry_delay(attempt, response=None):
    retry_after = (
        response.headers.get('Retry-After') if response is not None else None
    )
    if retry_after:
        try:
            return max(0.0, float(retry_after))
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(retry_after)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
                now = datetime.now(timezone.utc)
                return max(0.0, (retry_at - now).total_seconds())
            except (TypeError, ValueError):
                pass

    return (
        BASE_RETRY_DELAY_SECONDS * attempt
        + random.uniform(0, BASE_RETRY_DELAY_SECONDS)
    )


def graphql_query(query, variables=None):
    payload = {'query': query, 'variables': variables or {}}

    for attempt in range(1, MAX_ATTEMPTS + 1):
        throttle()
        try:
            response = requests.post(
                API_URL,
                json=payload,
                headers=HEADERS,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException:
            if attempt >= MAX_ATTEMPTS:
                raise
            time.sleep(_get_retry_delay(attempt))
            continue

        if response.status_code in RETRYABLE_STATUS_CODES and attempt < MAX_ATTEMPTS:
            time.sleep(_get_retry_delay(attempt, response))
            continue
        response.raise_for_status()
        break

    result = response.json()
    if 'errors' in result:
        raise RuntimeError('GraphQL errors: ' + json.dumps(result['errors']))

    return result['data']
