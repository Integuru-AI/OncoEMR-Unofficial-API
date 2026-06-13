from curl_cffi import requests


def run(headers, user_input):
    """Get scheduled orders for a specific location and date from the OncoEMR scheduler."""
    # Validate required inputs
    location_id = user_input.get("location_id")
    if not location_id:
        return {"status_code": 400, "body": {"error": "location_id is required"}}

    order_date = user_input.get("order_date")
    if not order_date:
        return {"status_code": 400, "body": {"error": "order_date is required"}}

    # Optional filters
    include_unscheduled = user_input.get("include_unscheduled", False)
    exclude_drugs = user_input.get("exclude_drugs", True)

    # Build query parameters
    params = {
        "locationId": location_id,
        "orderDate": order_date,  # YYYY-MM-DD format
        "includeUnscheduled": str(include_unscheduled).lower(),
        "excludeDrugs": str(exclude_drugs).lower(),
    }

    base_url = user_input.get("base_url", "").rstrip("/")
    if not base_url:
        return {"status_code": 400, "body": {"error": "base_url is required"}}

    try:
        result = _call_api(params, headers, base_url)
        return {"status_code": 200, "body": result}
    except PermissionError as e:
        return {"status_code": 401, "body": {"error": str(e)}}
    except Exception as e:
        return {"status_code": 500, "body": {"error": str(e)}}


# === PRIVATE ===


def _call_api(params, headers, base_url):
    """Fetch scheduler orders from OncoEMR API."""
    response = requests.get(
        f"{base_url}/pc/orders/scheduler/get-orders-for-location-for-date",
        params=params,
        headers={**headers, "Accept": "application/json"},
        impersonate="chrome131",
        timeout=30,
    )

    # Check for authentication errors (redirects to login page)
    if response.status_code == 200:
        content_type = response.headers.get("Content-Type", "")
        if "text/html" in content_type:
            raise PermissionError("Session expired")
        return response.json()

    if response.status_code in (401, 403):
        raise PermissionError("Session expired")

    raise Exception(f"API error {response.status_code}: {response.text}")
