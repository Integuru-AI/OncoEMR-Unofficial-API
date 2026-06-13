import json
import urllib.request

def run(headers, user_input):
    """
    List all available scheduling resources, optionally filtered by location.
    
    Returns resource names that can be used with check_availability_slots.
    Resources include rooms, chairs, practitioners, etc.
    """
    base_url = user_input.get("base_url", "")

    location_id = user_input.get("location_id")  # Optional filter
    
    url = f"{base_url}/pc/order-default-resources"
    
    req = urllib.request.Request(url, headers=headers, method="GET")
    
    try:
        with urllib.request.urlopen(req) as response:
            if response.status == 401 or response.status == 403:
                return {'status_code': 401, 'body': {'error': 'Session expired'}}
            resources = json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return {'status_code': 401, 'body': {'error': 'Session expired'}}
        body = e.read().decode() if e.fp else ""
        if "login" in body.lower() or "Account/Login" in body:
            return {'status_code': 401, 'body': {'error': 'Session expired'}}
        return {'status_code': e.code, 'body': {'error': f'API error: {e.code}'}}
    except Exception as e:
        return {'status_code': 500, 'body': {'error': str(e)}}
    
    # Filter by location if specified
    if location_id:
        # Include resources for this location AND global resources (null locationId)
        resources = [r for r in resources if r.get("locationId") == location_id or r.get("locationId") is None]
    
    # Format resources
    formatted = []
    for res in resources:
        formatted.append({
            "resource_name": res.get("resourceName"),
            "location_id": res.get("locationId"),
            "description": res.get("resourceDescription"),
            "resource_type": res.get("resourceType"),
            "sequence": res.get("sequence"),
            "always_show": res.get("alwaysShow", False),
            "max_allow": res.get("maxAllow", 0)
        })
    
    # Sort by location, then sequence
    formatted.sort(key=lambda x: (x["location_id"] or "", x["sequence"] or 0))
    
    return {
        'status_code': 200,
        'body': {
            'total_resources': len(formatted),
            'filter_location_id': location_id,
            'resources': formatted
        }
    }
