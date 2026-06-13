# OncoEMR Unofficial API

Unofficial Python integrations for OncoEMR.

## Integrations

- `oncoemr_list_locations.py` - `list_locations` (47 live events).
- `oncoemr_list_resources.py` - `list_resources` (20 live events).
- `oncoemr_get_scheduler_orders_for_location.py` - `get_scheduler_orders_for_location` (9 live events).
- `oncoemr_get_patient_orders_for_date.py` - `get_patient_orders_for_date` (8 live events).

## Usage

Each file exposes a `run(input, context)` or `run(headers, input)` style entrypoint, matching the source integration runtime.
Authenticated request headers/cookies are expected to be supplied by the caller when required.

Install dependencies:

```bash
pip install -r requirements.txt
```

## Info

This unofficial API is built by [Integuru.ai](https://integuru.ai/).

For custom requests or hosted authentication, contact richard@taiki.online.

See the [complete list of APIs by Integuru](https://github.com/Integuru-AI/APIs-by-Integuru).
