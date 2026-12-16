
import os

import requests


API_BASE_URL = os.getenv(
    "TRACEMIND_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

REQUEST_TIMEOUT = 300


class TraceMindAPIError(Exception):
    pass


def check_backend():

    try:

        response = requests.get(
            f"{API_BASE_URL}/ready",
            timeout=5
        )

        return response.status_code == 200

    except requests.RequestException:

        return False


def submit_query(query, filters=None):

    payload = {"query": query}

    if filters:
        payload["filters"] = filters

    try:

        response = requests.post(
            f"{API_BASE_URL}/api/v1/query",
            json=payload,
            timeout=(10, REQUEST_TIMEOUT)
        )

    except requests.Timeout:

        raise TraceMindAPIError(
            "The investigation timed out. "
            "Please try again."
        )

    except requests.ConnectionError:

        raise TraceMindAPIError(
            "Cannot connect to the TraceMind backend."
        )

    except requests.RequestException:

        raise TraceMindAPIError(
            "Unable to complete the request."
        )

    try:

        data = response.json()

    except ValueError:

        raise TraceMindAPIError(
            "The backend returned an invalid response."
        )

    if not response.ok:

        error = data.get("error", {})

        raise TraceMindAPIError(
            error.get(
                "message",
                "The backend could not process the request."
            )
        )

    return data
