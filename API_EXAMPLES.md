# API Usage Examples

This document provides example API calls to help you test the CDP functionality.

## 🔑 Authentication

All API requests require an `api_key` parameter. Use the test API keys from fixtures:

- **Acme Corp**: `acme_test_key_12345`
- **Beta Inc**: `beta_test_key_67890`

---

## 📥 Event Ingestion

### POST /api/webhook/events/

Ingest tracking events from customer websites.

**Request**:
```bash
curl -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "events": [
      {
        "event_type": "page_view",
        "user_id": "user_123",
        "anonymous_id": "anon_abc",
        "timestamp": "2024-01-15T12:00:00Z",
        "properties": {
          "page": "/products/widget",
          "referrer": "google.com",
          "device": "mobile"
        },
        "idempotency_key": "unique_key_1"
      },
      {
        "event_type": "purchase",
        "user_id": "user_123",
        "timestamp": "2024-01-15T12:05:00Z",
        "properties": {
          "product_id": "prod_123",
          "amount": 99.99,
          "currency": "USD"
        },
        "idempotency_key": "unique_key_2"
      }
    ]
  }'
```

**Response**:
```json
{
  "success": true,
  "processed": 2,
  "failed": 0
}
```

---

### GET /api/webhook/events/stats/

Get event statistics for debugging.

**Request**:
```bash
curl "http://localhost:8000/api/webhook/events/stats/?api_key=acme_test_key_12345"
```

**Response**:
```json
{
  "total_events": 150,
  "recent_events": [
    {
      "event_type": "purchase",
      "user_id": "user_123",
      "timestamp": "2024-01-15T12:05:00Z"
    }
  ]
}
```

---

## 👥 Audience Segments

### GET /api/audience/segments/

List all segments for an account.

**Request**:
```bash
curl "http://localhost:8000/api/audience/segments/?api_key=acme_test_key_12345"
```

**Response**:
```json
{
  "segments": [
    {
      "id": "770e8400-e29b-41d4-a716-446655440010",
      "name": "Recent Purchasers",
      "description": "Users who made a purchase in the last 30 days",
      "is_active": true,
      "member_count": 1250,
      "last_computed_at": "2024-01-15T10:00:00Z",
      "created_at": "2024-01-10T00:00:00Z"
    }
  ]
}
```

---

### POST /api/audience/segments/

Create a new segment.

**Request**:
```bash
curl -X POST http://localhost:8000/api/audience/segments/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "name": "Cart Abandoners",
    "description": "Users who added to cart but did not purchase in last 7 days",
    "filters": {
      "rules": [
        {
          "type": "event",
          "event_type": "add_to_cart",
          "timeframe": {"value": 7, "unit": "days"},
          "operator": "exists"
        },
        {
          "type": "event",
          "event_type": "purchase",
          "timeframe": {"value": 7, "unit": "days"},
          "operator": "not_exists"
        }
      ],
      "logic": "AND"
    },
    "is_active": true
  }'
```

**Response**:
```json
{
  "id": "new_segment_id",
  "name": "Cart Abandoners"
}
```

---

### POST /api/audience/segments/{segment_id}/refresh/

Trigger segment membership recalculation.

**Request**:
```bash
curl -X POST "http://localhost:8000/api/audience/segments/770e8400-e29b-41d4-a716-446655440010/refresh/?api_key=acme_test_key_12345"
```

**Response**:
```json
{
  "status": "success",
  "segment_id": "770e8400-e29b-41d4-a716-446655440010",
  "added": 45,
  "removed": 12,
  "total": 1250
}
```

---

### GET /api/audience/segments/{segment_id}/members/

List users in a segment.

**Request**:
```bash
curl "http://localhost:8000/api/audience/segments/770e8400-e29b-41d4-a716-446655440010/members/?api_key=acme_test_key_12345"
```

**Response**:
```json
{
  "segment_id": "770e8400-e29b-41d4-a716-446655440010",
  "total_members": 1250,
  "members": [
    {
      "user_id": "user_id_1",
      "external_id": "user_123",
      "added_at": "2024-01-15T10:00:00Z",
      "export_status": "pending"
    }
  ]
}
```

---

## 🔌 Integrations

### GET /api/integrations/

List all integrations for an account.

**Request**:
```bash
curl "http://localhost:8000/api/integrations/?api_key=acme_test_key_12345"
```

**Response**:
```json
{
  "integrations": [
    {
      "id": "990e8400-e29b-41d4-a716-446655440020",
      "platform": "facebook",
      "name": "Acme Facebook Ads",
      "status": "active",
      "last_sync_at": "2024-01-15T08:00:00Z"
    }
  ]
}
```

---

### POST /api/integrations/

Create a new integration.

**Request**:
```bash
curl -X POST http://localhost:8000/api/integrations/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "platform": "google_ads",
    "name": "Acme Google Ads",
    "credentials": {
      "access_token": "google_token_here",
      "customer_id": "123-456-7890",
      "developer_token": "dev_token_here"
    },
    "config": {
      "auto_sync": true,
      "sync_frequency": "daily"
    }
  }'
```

**Response**:
```json
{
  "id": "new_integration_id",
  "platform": "google_ads",
  "name": "Acme Google Ads"
}
```

---

## 🧪 Testing Scenarios

### Scenario 1: Complete User Journey

```bash
# 1. Ingest page view event
curl -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "events": [{
      "event_type": "page_view",
      "user_id": "test_user_1",
      "timestamp": "2024-01-15T12:00:00Z",
      "properties": {"page": "/products/widget"}
    }]
  }'

# 2. Ingest purchase event
curl -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "events": [{
      "event_type": "purchase",
      "user_id": "test_user_1",
      "timestamp": "2024-01-15T12:05:00Z",
      "properties": {"amount": 99.99}
    }]
  }'

# 3. Refresh "Recent Purchasers" segment
curl -X POST "http://localhost:8000/api/audience/segments/770e8400-e29b-41d4-a716-446655440010/refresh/?api_key=acme_test_key_12345"

# 4. Verify user is in segment
curl "http://localhost:8000/api/audience/segments/770e8400-e29b-41d4-a716-446655440010/members/?api_key=acme_test_key_12345"
```

---

### Scenario 2: Multi-Tenancy Test

```bash
# Create event for Account A
curl -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "events": [{"event_type": "purchase", "user_id": "user_a"}]
  }'

# Create event for Account B
curl -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "beta_test_key_67890",
    "events": [{"event_type": "purchase", "user_id": "user_b"}]
  }'

# Verify Account A only sees their events
curl "http://localhost:8000/api/webhook/events/stats/?api_key=acme_test_key_12345"

# Verify Account B only sees their events
curl "http://localhost:8000/api/webhook/events/stats/?api_key=beta_test_key_67890"
```

---

### Scenario 3: Idempotency Test

```bash
# Send event with idempotency key
curl -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "events": [{
      "event_type": "purchase",
      "user_id": "user_1",
      "idempotency_key": "test_idem_key_123"
    }]
  }'

# Send same event again (should be deduplicated)
curl -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "events": [{
      "event_type": "purchase",
      "user_id": "user_1",
      "idempotency_key": "test_idem_key_123"
    }]
  }'

# Check event count (should only be 1)
curl "http://localhost:8000/api/webhook/events/stats/?api_key=acme_test_key_12345"
```

---

## 🐍 Python Example

```python
import requests

BASE_URL = "http://localhost:8000"
API_KEY = "acme_test_key_12345"

# Ingest events
def ingest_events(events):
    response = requests.post(
        f"{BASE_URL}/api/webhook/events/",
        json={
            "api_key": API_KEY,
            "events": events
        }
    )
    return response.json()

# Create segment
def create_segment(name, filters):
    response = requests.post(
        f"{BASE_URL}/api/audience/segments/",
        json={
            "api_key": API_KEY,
            "name": name,
            "filters": filters,
            "is_active": True
        }
    )
    return response.json()

# Refresh segment
def refresh_segment(segment_id):
    response = requests.post(
        f"{BASE_URL}/api/audience/segments/{segment_id}/refresh/",
        params={"api_key": API_KEY}
    )
    return response.json()

# Example usage
if __name__ == "__main__":
    # Ingest purchase event
    result = ingest_events([{
        "event_type": "purchase",
        "user_id": "user_123",
        "properties": {"amount": 99.99}
    }])
    print(f"Ingested: {result}")
    
    # Create segment
    segment = create_segment(
        name="High Value Purchasers",
        filters={
            "rules": [{
                "type": "event",
                "event_type": "purchase",
                "timeframe": {"value": 30, "unit": "days"},
                "operator": "exists",
                "properties": {
                    "amount": {"operator": ">", "value": 50}
                }
            }],
            "logic": "AND"
        }
    )
    print(f"Segment created: {segment}")
    
    # Refresh membership
    result = refresh_segment(segment['id'])
    print(f"Refresh result: {result}")
```

---

## 📊 Testing Your Implementation

### Test Time-Windowed Segments

```bash
# 1. Create old events (should NOT match)
curl -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "events": [{
      "event_type": "purchase",
      "user_id": "user_old",
      "timestamp": "2023-01-01T12:00:00Z"
    }]
  }'

# 2. Create recent events (should match)
curl -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "events": [{
      "event_type": "purchase",
      "user_id": "user_recent",
      "timestamp": "2024-01-15T12:00:00Z"
    }]
  }'

# 3. Refresh "Recent Purchasers" (last 30 days)
curl -X POST "http://localhost:8000/api/audience/segments/770e8400-e29b-41d4-a716-446655440010/refresh/?api_key=acme_test_key_12345"

# 4. Check members (should only include user_recent)
curl "http://localhost:8000/api/audience/segments/770e8400-e29b-41d4-a716-446655440010/members/?api_key=acme_test_key_12345"
```

---

## 🔍 Debugging Tips

### Check Database State

```bash
# Connect to Postgres
docker-compose exec postgres psql -U cdp_user -d cdp_assessment

# View events
SELECT event_type, COUNT(*) FROM events GROUP BY event_type;

# View segment memberships
SELECT s.name, COUNT(sm.id) as member_count 
FROM segments s 
LEFT JOIN segment_memberships sm ON s.id = sm.segment_id 
GROUP BY s.name;

# Check for multi-tenancy issues
SELECT account_id, COUNT(*) FROM events GROUP BY account_id;
```

### View Celery Tasks

```bash
# View worker logs
docker-compose logs -f celery_worker

# Trigger manual segment refresh
docker-compose exec api python manage.py shell
>>> from cdp.utilities.tasks import refresh_segment_task
>>> result = refresh_segment_task.delay('segment_id_here')
>>> print(result.get())
```

---

Happy testing! 🚀

