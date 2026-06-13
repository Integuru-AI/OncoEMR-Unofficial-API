import json
import urllib.request

def run(headers, user_input):
    """
    List all available locations with their scheduling settings.
    
    Returns location IDs, names, business hours, and slot durations.
    Use the location_id from this list for the check_availability_slots integration.
    """
    base_url = user_input.get("base_url", "")

    url = f"{base_url}/po/locations"
    
    req = urllib.request.Request(url, headers=headers, method="GET")
    
    try:
        with urllib.request.urlopen(req) as response:
            if response.status == 401 or response.status == 403:
                return {'status_code': 401, 'body': {'error': 'Session expired'}}
            locations = json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return {'status_code': 401, 'body': {'error': 'Session expired'}}
        body = e.read().decode() if e.fp else ""
        if "login" in body.lower() or "Account/Login" in body:
            return {'status_code': 401, 'body': {'error': 'Session expired'}}
        return {'status_code': e.code, 'body': {'error': f'API error: {e.code}'}}
    except Exception as e:
        return {'status_code': 500, 'body': {'error': str(e)}}
    
    # Format locations for easier consumption
    formatted = []
    for loc in locations:
        # Convert schedule times (stored as 730 for 7:30 AM)
        sched_start = loc.get("schedStart24hr", 0)
        sched_end = loc.get("schedEnd24hr", 2400)
        
        start_hr = sched_start // 100
        start_min = sched_start % 100
        end_hr = sched_end // 100
        end_min = sched_end % 100
        
        formatted.append({
            "location_id": loc.get("id"),
            "name": loc.get("name"),
            "schedule_start": f"{start_hr:02d}:{start_min:02d}",
            "schedule_end": f"{end_hr:02d}:{end_min:02d}",
            "slot_duration_minutes": loc.get("slotDurationMin", 15),
            "phone": loc.get("phone"),
            "address": loc.get("address")
        })
    
    return {
        'status_code': 200,
        'body': {
            'total_locations': len(formatted),
            'locations': formatted
        }
    }
