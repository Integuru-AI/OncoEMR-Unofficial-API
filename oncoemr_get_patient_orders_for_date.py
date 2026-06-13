"""
Get Patient Orders for Date Integration for OncoEMR

Retrieves all scheduled orders for a patient on a specific date,
enriched with location names, practitioner names, and full status details.
"""

from curl_cffi import requests
import json
import base64
from datetime import datetime


def run(headers, user_input):
    """
    Get all orders for a patient on a specific date with enriched details.

    Args:
        headers: Dict containing Cookie header with oe-access-token
        user_input: Dict with patient_id and date (YYYY-MM-DD)

    Returns:
        Dict with status_code and body containing list of enriched orders
    """
    base_url = BASE_URL

    # Validate required inputs
    patient_id = user_input.get("patient_id")
    date = user_input.get("date")  # YYYY-MM-DD

    if not patient_id:
        return {"status_code": 400, "body": {"error": "patient_id is required"}}
    if not date:
        return {"status_code": 400, "body": {"error": "date is required (YYYY-MM-DD)"}}

    # Convert date to API format: "Day, M/D/YYYY"
    try:
        dt = datetime.strptime(date, "%Y-%m-%d")
        date_api = dt.strftime("%a, %-m/%-d/%Y")
    except ValueError as e:
        return {"status_code": 400, "body": {"error": f"Invalid date format: {str(e)}. Use YYYY-MM-DD"}}

    # Build request headers
    api_headers = {
        **headers,
        "Accept": "*/*",
        "Content-Type": "application/json",
        "Origin": base_url,
        "Referer": f"{base_url}/nav/scheduler",
    }

    # Step 1: Get orders for date
    url = f"{base_url}/pc/orders/scheduler/get-patient-orders-for-date"
    params = {
        "patientId": patient_id,
        "orderDate": date_api,
        "excludeDrugs": "true"
    }

    try:
        resp = requests.get(
            url,
            params=params,
            headers=api_headers,
            impersonate="chrome131",
            timeout=30
        )

        if _is_auth_failure(resp):
            return {"status_code": 401, "body": {"error": "Session expired"}}

        if resp.status_code != 200:
            return {"status_code": resp.status_code, "body": {"error": f"API error: {resp.text}"}}

        orders_raw = resp.json()

        if not orders_raw:
            return {
                "status_code": 200,
                "body": {
                    "patient_id": patient_id,
                    "date": date,
                    "order_count": 0,
                    "orders": []
                }
            }

        # Step 2: Get complete details for each order
        # This gives us approvalStatus, administrationStatus, and scheduled time
        order_details = {}
        for order in orders_raw:
            order_id = order.get("id")
            complete = _get_complete_order(base_url, api_headers, patient_id, order_id, date)
            if complete:
                order_details[order_id] = complete

        # Step 3: Collect unique location and practitioner IDs
        location_ids = set()
        practitioner_ids = set()
        for order in orders_raw:
            if order.get("location"):
                location_ids.add(order["location"])
            if order.get("associatedPractitioner"):
                practitioner_ids.add(order["associatedPractitioner"])

        # Step 4: Batch fetch location names
        location_names = _get_location_names(base_url, api_headers, list(location_ids))

        # Step 5: Batch fetch practitioner names
        practitioner_names = _get_practitioner_names(base_url, api_headers, list(practitioner_ids))

        # Step 6: Build enriched order list
        orders = []
        for order in orders_raw:
            order_id = order.get("id")
            location_id = order.get("location")
            practitioner_id = order.get("associatedPractitioner")

            # Get complete order details if available
            complete = order_details.get(order_id, {})

            # Use occurrenceDateTime from complete order (includes scheduled time)
            # Fall back to basic order data if complete order not available
            occurrence_dt = complete.get("occurrenceDateTime") or order.get("occurrenceDateTime")

            orders.append({
                "id": order_id,
                "componentName": order.get("componentName"),
                "practitioner": {
                    "id": practitioner_id,
                    "name": practitioner_names.get(practitioner_id)
                },
                "location": {
                    "id": location_id,
                    "name": location_names.get(location_id)
                },
                "occurrenceDateTime": occurrence_dt,
                "durationValue": order.get("durationValue"),
                "status": order.get("status"),
                "approvalStatus": complete.get("approvalStatus"),
                "administrationStatus": complete.get("administrationStatus")
            })

        return {
            "status_code": 200,
            "body": {
                "patient_id": patient_id,
                "date": date,
                "order_count": len(orders),
                "orders": orders
            }
        }

    except Exception as e:
        return {"status_code": 500, "body": {"error": f"Request failed: {str(e)}"}}


# === PRIVATE ===


def _is_auth_failure(response):
    """Check if response indicates authentication failure."""
    if response.status_code in (302, 303) and "/Login" in response.headers.get("Location", ""):
        return True
    if response.status_code == 200 and "login" in response.text.lower()[:500]:
        return True
    if response.status_code == 401:
        return True
    return False


def _get_complete_order(base_url, headers, patient_id, order_id, order_date):
    """Fetch complete order details including status fields."""
    url = f"{base_url}/pc/orders/get-complete-order"
    params = {
        "patientId": patient_id,
        "orderId": order_id,
        "orderDate": order_date
    }

    try:
        resp = requests.get(url, params=params, headers=headers, impersonate="chrome131", timeout=30)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return None


def _get_location_names(base_url, headers, location_ids):
    """Fetch location names for a list of location IDs."""
    if not location_ids:
        return {}

    names = {}
    # The API accepts multiple locationIds as repeated params
    url = f"{base_url}/po/locations"
    params = [("locationIds", lid) for lid in location_ids]

    try:
        resp = requests.get(url, params=params, headers=headers, impersonate="chrome131", timeout=30)
        if resp.status_code == 200:
            locations = resp.json()
            for loc in locations:
                names[loc.get("id")] = loc.get("name")
    except Exception:
        pass

    return names


def _get_practitioner_names(base_url, headers, practitioner_ids):
    """Fetch practitioner names for a list of practitioner IDs."""
    if not practitioner_ids:
        return {}

    names = {}
    # The API accepts multiple providerIds as repeated params
    url = f"{base_url}/po/providers"
    params = [("providerIds", pid) for pid in practitioner_ids]

    try:
        resp = requests.get(url, params=params, headers=headers, impersonate="chrome131", timeout=30)
        if resp.status_code == 200:
            providers = resp.json()
            for prov in providers:
                prov_id = prov.get("id")
                first_name = prov.get("firstName") or ""
                last_name = prov.get("lastName") or ""
                # Build display name: "FirstName LastName"
                name = f"{first_name} {last_name}".strip()
                if name:
                    names[prov_id] = name
    except Exception:
        pass

    return names
