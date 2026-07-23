# CDP Architecture Overview

This document provides system design context for the assessment. Understanding this architecture will help you tackle the challenges effectively.

---

## 🏗️ High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Customer Websites                            │
│                  (Tracking events via JS SDK)                    │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 │ POST /api/webhook/events
                 │
┌────────────────▼────────────────────────────────────────────────┐
│                       Event Ingestion API                        │
│                    (Django REST Framework)                       │
│                                                                  │
│  • Validates incoming events                                    │
│  • Authenticates via API key (multi-tenant)                     │
│  • Deduplicates based on idempotency_key                        │
│  • Creates TrackingUser & Event records                         │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 │ Writes to
                 │
┌────────────────▼────────────────────────────────────────────────┐
│                        PostgreSQL                                │
│                                                                  │
│  Tables:                                                         │
│  • accounts          - Multi-tenant account data                │
│  • tracking_users    - Users being tracked                      │
│  • events            - Raw event data (high volume)             │
│  • segments          - Audience definitions                     │
│  • segment_memberships - Which users are in which segments      │
│  • integrations      - External platform connections            │
│  • segment_exports   - Export job tracking                      │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 │ Queried by
                 │
┌────────────────▼────────────────────────────────────────────────┐
│                     Audience Engine                              │
│                  (Segment Evaluation Logic)                      │
│                                                                  │
│  • Evaluates segment filter rules                               │
│  • Time-windowed queries (last N days)                          │
│  • Computes segment membership                                  │
│  • Updates segment_memberships table                            │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 │ Triggers
                 │
┌────────────────▼────────────────────────────────────────────────┐
│                      Celery + Redis                              │
│                   (Background Job Queue)                         │
│                                                                  │
│  Tasks:                                                          │
│  • refresh_segment_task       - Recompute memberships           │
│  • sync_segment_to_integration - Export to platforms            │
│  • cleanup_old_events_task    - Data retention                  │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 │ Syncs to
                 │
┌────────────────▼────────────────────────────────────────────────┐
│               Integration Platform Clients                       │
│                                                                  │
│  • FacebookAdsClient    - Custom Audiences                      │
│  • GoogleAdsClient      - Customer Match                        │
│  • (Future: TikTok, LinkedIn, etc.)                             │
│                                                                  │
│  Each client:                                                    │
│  • Handles platform-specific auth                               │
│  • Implements retry with exponential backoff                    │
│  • Respects rate limits                                         │
│  • Hashes PII before sending                                    │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 │ HTTP Requests
                 │
┌────────────────▼────────────────────────────────────────────────┐
│             External Marketing Platforms                         │
│                                                                  │
│  • Facebook Marketing API                                        │
│  • Google Ads API                                                │
│  • TikTok Ads API                                                │
└──────────────────────────────────────────────────────────────────┘
```

---

## 🗂️ Data Models

### Core Entities

#### 1. Account (Multi-Tenant Root)
```python
{
    "id": "uuid",
    "name": "Acme Corp",
    "api_key": "acme_key_123",  # For webhook auth
    "event_retention_days": 90,
    "timezone": "America/New_York"
}
```

**Purpose**: Isolate data between customers. Every query MUST filter by account.

---

#### 2. TrackingUser
```python
{
    "id": "uuid",
    "account_id": "uuid",         # FK to Account
    "external_id": "user_12345",  # Customer's user ID
    "anonymous_id": "anon_xyz",   # Cookie-based ID
    "properties": {               # JSON field
        "email": "user@example.com",
        "name": "John Doe",
        "plan": "premium"
    },
    "first_seen_at": "timestamp",
    "last_seen_at": "timestamp"
}
```

**Purpose**: Represents a user being tracked. Used for segment membership.

---

#### 3. Event (High Volume)
```python
{
    "id": "uuid",
    "account_id": "uuid",
    "user_id": "uuid",             # FK to TrackingUser (nullable)
    "event_type": "purchase",      # e.g., page_view, signup, purchase
    "properties": {                # JSON field
        "product_id": "prod_123",
        "amount": 99.99,
        "currency": "USD"
    },
    "idempotency_key": "unique",   # For deduplication
    "timestamp": "2024-01-15T12:00:00Z",
    "received_at": "2024-01-15T12:00:01Z"
}
```

**Volume**: Millions of events per account. Needs careful indexing.

---

#### 4. Segment (Audience Definition)
```python
{
    "id": "uuid",
    "account_id": "uuid",
    "name": "Recent Purchasers",
    "filters": {                   # JSON field
        "rules": [
            {
                "type": "event",
                "event_type": "purchase",
                "timeframe": {"value": 30, "unit": "days"},
                "operator": "exists"
            }
        ],
        "logic": "AND"
    },
    "is_active": true,
    "member_count": 1250,
    "last_computed_at": "timestamp"
}
```

**Purpose**: Defines audience criteria. Evaluated by SegmentEngine.

---

#### 5. SegmentMembership (Join Table)
```python
{
    "id": "uuid",
    "segment_id": "uuid",
    "user_id": "uuid",
    "added_at": "timestamp",
    "export_status": "pending",    # pending, exported, failed
    "last_exported_at": "timestamp"
}
```

**Volume**: High. Grows with users × segments. Needs optimization.

---

#### 6. Integration (External Platform)
```python
{
    "id": "uuid",
    "account_id": "uuid",
    "platform": "facebook",         # facebook, google_ads, tiktok
    "name": "Acme Facebook Ads",
    "credentials": {                # JSON (TODO: encrypt!)
        "access_token": "token",
        "ad_account_id": "123456"
    },
    "status": "active",
    "rate_limit_per_hour": 100,
    "last_sync_at": "timestamp"
}
```

**Security Note**: Credentials stored in plaintext (candidates should consider encryption).

---

## 🔄 Key Workflows

### 1. Event Ingestion Flow

```
Client JS SDK
    │
    ├─ Collects user actions (page view, click, purchase)
    │
    └─> POST /api/webhook/events
           {
               "api_key": "account_key",
               "events": [
                   {
                       "event_type": "purchase",
                       "user_id": "user_123",
                       "timestamp": "2024-01-15T12:00:00Z",
                       "properties": {"amount": 99.99},
                       "idempotency_key": "unique_key"
                   }
               ]
           }
           │
           ├─ Validate API key → Get Account
           ├─ Check idempotency_key (dedupe)
           ├─ Get or create TrackingUser
           ├─ Create Event record
           │
           └─> Return: {processed: 1, failed: 0}
```

**Challenges**:
- High volume (1000s/sec)
- Need deduplication
- Must handle batch inserts efficiently

---

### 2. Segment Computation Flow

```
Celery Beat (scheduler)
    │
    └─> refresh_all_segments_task (runs hourly)
           │
           ├─ For each active Segment:
           │     │
           │     └─> refresh_segment_task(segment_id)
           │            │
           │            ├─ SegmentEngine.compute_membership()
           │            │     │
           │            │     ├─ Parse filter rules
           │            │     ├─ Query Events table (time-windowed)
           │            │     ├─ Evaluate conditions (AND/OR logic)
           │            │     └─> Return: Set of user_ids
           │            │
           │            └─ SegmentEngine.sync_membership()
           │                  │
           │                  ├─ Compare current vs new members
           │                  ├─ Add new memberships
           │                  ├─ Remove old memberships
           │                  └─ Update segment.member_count
```

**Challenges**:
- Complex filter evaluation
- Time-window calculations
- Query optimization (avoid N+1)
- Handle millions of events

---

### 3. Segment Export Flow

```
API or Scheduler
    │
    └─> sync_segment_to_integration_task(segment_id, integration_id)
           │
           ├─ Create SegmentExport record (for idempotency)
           │
           ├─ Get pending SegmentMemberships
           │     └─> WHERE export_status = 'pending'
           │
           ├─ Extract user emails from properties
           │
           ├─ Create integration client (Facebook/Google)
           │     │
           │     ├─ Check rate limits (distributed coordination)
           │     ├─ Create audience (if doesn't exist)
           │     ├─ Hash user emails (SHA256)
           │     └─ POST to platform API (with retry)
           │
           ├─ Handle API response
           │     ├─ Success: Mark as exported
           │     └─ Failure: Retry with backoff
           │
           └─ Update Integration.last_sync_at
```

**Challenges**:
- Idempotency (safe to retry)
- Rate limiting across workers
- Partial failures
- Platform-specific requirements (hashing, batching)

---

## 🚨 Known Issues (For Candidates to Fix)

### 1. Performance Issues

**N+1 Queries**:
```python
# BAD: In SegmentListView
segments = Segment.objects.filter(account=account)
for segment in segments:
    count = segment.memberships.count()  # Separate query!

# GOOD: Use annotation
segments = Segment.objects.filter(account=account).annotate(
    membership_count=Count('memberships')
)
```

**Missing Indexes**:
- `Event`: Need composite index on (account, event_type, timestamp)
- `SegmentMembership`: Need index on (segment, export_status)
- `TrackingUser`: Need index on (account, last_seen_at)

---

### 2. Incomplete Retry Logic

```python
# CURRENT: Fixed delay (BAD)
if attempt < max_retries - 1:
    time.sleep(2)  # Always 2 seconds!

# SHOULD: Exponential backoff with jitter
wait = min(base * (2 ** attempt) + random(0, jitter), max_delay)
time.sleep(wait)
```

---

### 3. No Distributed Rate Limiting

Multiple Celery workers can exceed integration rate limits because they don't coordinate.

**Solution**: Use Redis for distributed rate limiting.

---

### 4. Incomplete Segment Engine

Time-window filtering doesn't work correctly:
- Doesn't handle hours/minutes
- No event property filtering
- Count operators incomplete

---

### 5. Multi-Tenancy Risks

Some queries missing `account` filters. Could leak data across accounts!

---

## 🎯 Scalability Considerations

### Current Limits

| Component | Current | Target | Bottleneck |
|-----------|---------|--------|------------|
| Event ingestion | 1k/sec | 100k/sec | Synchronous processing |
| Segment computation | 10k users | 10M users | Query optimization |
| Integration syncs | 1 worker | 100 workers | Rate limit coordination |

### Scaling Strategies

1. **Event Ingestion**:
   - Use message queue (Kafka, Kinesis)
   - Batch processing
   - Async workers

2. **Segment Computation**:
   - Incremental refresh (delta computation)
   - Caching layer (Redis)
   - Query optimization

3. **Integration Syncs**:
   - Distributed rate limiting
   - Worker pools per integration
   - Circuit breakers

---

## 🔒 Security Considerations

1. **Multi-Tenancy**: ALL queries must filter by `account_id`
2. **Credentials**: Integration credentials stored in plaintext (should encrypt)
3. **PII Hashing**: Must hash emails/phones before sending to platforms
4. **API Authentication**: Use API keys for webhook, consider OAuth for dashboard

---

## 📊 Monitoring & Observability

### Key Metrics to Track

1. **Event Ingestion**:
   - Events/second
   - Processing latency
   - Error rate

2. **Segment Computation**:
   - Computation time per segment
   - Member count changes
   - Failed refreshes

3. **Integration Syncs**:
   - Sync success rate
   - API latency
   - Rate limit hits

4. **Database**:
   - Query performance
   - Connection pool usage
   - Table sizes

---

## 🛠️ Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Web Framework | Django 4.2 + DRF | API endpoints |
| Database | PostgreSQL 15 | Relational data |
| Task Queue | Celery + Redis | Background jobs |
| Caching | Redis | Rate limiting, caching |
| Testing | Pytest | Unit & integration tests |
| Linting | Ruff + mypy | Code quality |

---

## 📚 Additional Resources

- [Django Query Optimization](https://docs.djangoproject.com/en/4.2/topics/db/optimization/)
- [Celery Best Practices](https://docs.celeryproject.org/en/stable/userguide/tasks.html#tips-and-best-practices)
- [Facebook Marketing API](https://developers.facebook.com/docs/marketing-api/)
- [Google Ads API](https://developers.google.com/google-ads/api/docs/start)
- [Multi-Tenant Architecture Patterns](https://docs.microsoft.com/en-us/azure/architecture/guide/multitenant/overview)

---

This architecture powers the assessment challenges. Understanding these patterns will help you implement robust, scalable solutions. Good luck! 🚀

