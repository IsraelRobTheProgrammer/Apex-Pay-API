import httpx
from typing import Any, Optional
from api.core.config import settings as st
from api.core.exceptions import FlutterwaveWalletCreationError


FLUTTERWAVE_BASE_URL = st.flutterwave_base_url.rstrip("/")
FLUTTERWAVE_SECRET_KEY = st.flutterwave_secret_key

async def flutterwave_request(
    method: str,
    path: str,
    *,
    json_body: Optional[dict[str, Any]] = None,
    params: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {FLUTTERWAVE_SECRET_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    async with httpx.AsyncClient(base_url=FLUTTERWAVE_BASE_URL, timeout=30.0) as client:
        response = await client.request(
            method=method,
            url=path,
            headers=headers,
            json=json_body,
            params=params,
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise FlutterwaveWalletCreationError(
            f"Flutterwave returned non-JSON response with status {response.status_code}"
        ) from exc

    if response.status_code >= 400:
        message = payload.get("message") or payload.get("error") or "Unknown Flutterwave error"
        raise FlutterwaveWalletCreationError(
            f"Flutterwave request failed ({response.status_code}): {message}"
        )

    return payload
