# Mid-Level Backend Engineer Assessment Tasks (4-6 Years Experience)

**Estimated Time**: 3-4 hours  
**Tier**: 🟡 Mid

This assessment tests skills you'd use daily on our CDP team: building scalable data pipelines, optimizing queries, implementing retry logic, and ensuring multi-tenant data isolation.

---

## 📋 Task Overview

You have **6 core tasks** and **2 bonus challenges**. Pick at least **2 core tasks** and **2 bonus challenges** to demonstrate your skills. Quality over quantity - we value well-implemented solutions.

### Tasks (Pick at least 2 core tasks and 2 bonus challenges)

**Core Tasks**:
1. **[CRITICAL] Segment Engine: Time-Windowed Filtering**
2. **[CRITICAL] Retry & Backoff: Fix Integration Client**  
3. **[PRODUCTION] Performance: N+1 Queries & Indexes**
4. **[SECURITY] Multi-Tenancy: Data Isolation Audit**
5. **[SCALABILITY] Idempotency: Safe Segment Exports**
6. **[INFRASTRUCTURE] Rate Limiting: Distributed Coordination**

**Bonus Tasks**:
7. **[SYSTEM DESIGN] Event Ingestion Pipeline Design Doc**
8. **[OBSERVABILITY] Structured Logging with Correlation IDs**

---

## Task 1: Segment Engine - Time-Windowed Filtering ⚠️ CRITICAL

### Problem

The segment engine (`cdp/audience/engine.py`) has incomplete time-window filtering. Segments like "users who purchased in the last 30 days" don't work correctly.

**File**: `cdp/audience/engine.py`  
**Function**: `SegmentEngine._evaluate_event_rule()`

### What's Broken

```python
# Current implementation (INCOMPLETE):
if timeframe:
    window_value = timeframe.get('value', 30)
    window_unit = timeframe.get('unit', 'days')
    # TODO: Calculate cutoff correctly
    cutoff = timezone.now() - timedelta(days=window_value)  # Wrong for hours/minutes!
    event_query = event_query.filter(timestamp__gte=cutoff)
```

### Requirements

**Must implement**:
1. ✅ Time windows: days, hours, minutes
2. ✅ Count operators: `>=`, `>`, `<=`, `<`, `==`
3. ✅ Event property filtering (e.g., `properties.amount > 100`)
4. ✅ `not_exists` operator (users who DIDN'T do an event)
5. ✅ Query optimization (avoid loading all events in memory)

**Test cases to pass**:
- "Users with 3+ purchases in last 30 days" 
- "Users who viewed product but didn't purchase in last 7 days"
- "Users with purchase amount > $100 in last 90 days"

### Acceptance Criteria

- [ ] All time units working (days, hours, minutes)
- [ ] Count filtering works (at least N, at most N)
- [ ] Property filtering on event JSON fields
- [ ] Queries use database aggregation (not Python loops)
- [ ] Tests cover edge cases (no events, boundary dates)
- [ ] Performance: <500ms for 100k events

### Hints

- Use Django's `__gte`, `__lte` for timestamp filtering
- Use `annotate(Count('id'))` for count-based filtering  
- For JSON fields: `properties__amount__gt=100`
- Consider timezone handling (UTC vs account timezone)

---

## Task 2: Retry & Backoff - Fix Integration Client ⚠️ CRITICAL

### Problem

The integration client (`cdp/integrations/base.py`) has naive retry logic. It uses fixed delays instead of exponential backoff with jitter, causing:
- Thundering herd when multiple workers retry simultaneously
- Longer-than-needed retry delays  
- Ignoring platform-specific rate limit headers

**File**: `cdp/integrations/base.py`  
**Method**: `BaseIntegrationClient.request_with_retry()`

### What's Wrong

```python
# WRONG: Fixed delay
if attempt < max_retries - 1:
    time.sleep(2)  # Always 2 seconds!
    continue
```

### Requirements

**Implement exponential backoff with jitter**:

```
wait_time = min(base_delay * (2 ** attempt) + random(0, jitter), max_delay)
```

Where:
- `base_delay` = 1 second
- `jitter` = ±500ms (prevent thundering herd)
- `max_delay` = 60 seconds (cap exponential growth)

**Must handle**:
1. ✅ Exponential backoff: 1s, 2s, 4s, 8s, 16s...
2. ✅ Jitter: randomize wait time by ±500ms
3. ✅ Respect `Retry-After` header (RFC 7231)
4. ✅ Classify errors:
   - **Retryable**: 429, 5xx, timeouts
   - **Not retryable**: 401, 403, 400
5. ✅ Add timeout configuration (default: 30s)

### Acceptance Criteria

- [ ] Exponential backoff implemented correctly
- [ ] Jitter prevents synchronized retries
- [ ] Respects `Retry-After` header from APIs
- [ ] Non-retryable errors fail immediately
- [ ] Configurable timeout per request
- [ ] Unit tests prove retry timing

### Test Scenario

```python
# Mock API that:
# - Returns 429 with Retry-After: 5
# - Then returns 200 OK

# Your client should:
# 1. Get 429
# 2. Wait 5 seconds (respect Retry-After)
# 3. Retry and succeed
```

---

## Task 3: Performance - N+1 Queries & Indexes 🚀

### Problem

Multiple views have N+1 query problems. For example, `SegmentListView` loads segments, then queries memberships for each one separately.

**Files**:
- `cdp/audience/views.py` (SegmentListView, SegmentMembershipView)
- `cdp/webhook/views.py` (EventStatsView)

### What's Happening

```python
# BAD: N+1 query
segments = Segment.objects.filter(account=account)
for segment in segments:
    membership_count = segment.memberships.count()  # Query per segment!
```

### Requirements

**Part A: Fix N+1 Queries**

Fix these views:
1. `SegmentListView.get()`
2. `SegmentMembershipView.get()`  
3. `EventStatsView.get()`

**Part B: Add Missing Indexes**

Analyze slow queries and add indexes to:
- `Event` model (account + event_type + timestamp composite)
- `SegmentMembership` model (segment + export_status)
- `TrackingUser` model (account + last_seen_at)

**Part C: Explain Your Changes**

Write a brief explanation (in comments or SOLUTION.md):
- Which queries were slow?
- How did you identify them?
- What indexes did you add and why?

### Acceptance Criteria

- [ ] All N+1 queries fixed
- [ ] Views use `select_related` or `prefetch_related`
- [ ] At least 3 new indexes added with justification
- [ ] Query count reduced (use `django-silk` or `nplusone`)
- [ ] Performance tests show improvement

### Tools

```bash
# Install query profiler
pip install nplusone

# Add to settings.py
MIDDLEWARE = [
    'nplusone.ext.django.NPlusOneMiddleware',
]
```

---

## Task 4: Multi-Tenancy - Data Isolation Audit 🔒

### Problem

The CDP is multi-tenant (each account's data must be isolated). Some queries might leak data across accounts if not properly filtered.

**Goal**: Audit ALL queries and ensure account filtering.

### Requirements

**Audit these models/views**:
1. `Event` queries
2. `Segment` queries  
3. `TrackingUser` queries
4. `SegmentMembership` queries

**Must check**:
- Do all queries filter by `account` or `account_id`?
- Are there any missing `account` filters?
- Can one account see another's data?

**Fix any violations** you find.

### High-Risk Areas

```python
# DANGER: No account filter!
events = Event.objects.filter(event_type='purchase')  # Leaks across accounts!

# SAFE: Account filtered
events = Event.objects.filter(account=account, event_type='purchase')
```

### Deliverable

**Create**: `SECURITY_AUDIT.md`

Document:
1. Files audited
2. Vulnerabilities found (if any)
3. Fixes applied
4. Recommendations for preventing future issues

### Acceptance Criteria

- [ ] All queries checked for account filtering
- [ ] Any leaks documented and fixed
- [ ] Tests prove isolation (account A can't see account B's data)
- [ ] Audit document submitted

---

## Task 5: Idempotency - Safe Segment Exports 🔁

### Problem

The `sync_segment_to_integration_task` Celery task is NOT fully idempotent. If it fails mid-execution and retries, it might:
- Create duplicate audiences on external platforms
- Export users multiple times
- Inconsistent state if partial success

**File**: `cdp/utilities/tasks.py`  
**Function**: `sync_segment_to_integration_task()`

### Requirements

**Make the task fully idempotent**:

1. ✅ Use `SegmentExport` model to track state
2. ✅ Check export status before starting
3. ✅ If export already completed, skip
4. ✅ Handle partial failures (some users exported, some failed)
5. ✅ Use database transactions correctly
6. ✅ Generate idempotency keys for external API calls

### Scenario to Handle

```
1. Task starts, creates export record
2. Creates audience on Facebook (gets audience_id)
3. Exports 5000 users successfully
4. Network error while exporting next 5000
5. Task fails and retries

On retry:
- Should NOT create duplicate audience
- Should resume from user 5001
- Should mark previously exported users
```

### Acceptance Criteria

- [ ] Task can be retried safely without duplicates
- [ ] Uses `SegmentExport` for state tracking
- [ ] Handles partial success (resumes, doesn't restart)
- [ ] External APIs receive idempotency keys
- [ ] Tests prove idempotency with retries

---

## Task 6: Rate Limiting - Distributed Coordination 🚦

### Problem

The `_check_integration_rate_limit()` function is a stub. Multiple Celery workers might sync to the same integration simultaneously, exceeding rate limits.

**File**: `cdp/utilities/tasks.py`  
**Function**: `_check_integration_rate_limit()`

### Challenge

Facebook allows 100 API calls/hour per account. If 10 workers are running, they must coordinate to stay under the limit.

### Requirements

**Implement distributed rate limiting using Redis**:

Use one of these algorithms:
- **Token Bucket**: Refill N tokens per interval
- **Sliding Window**: Count requests in rolling time window

**Must handle**:
1. ✅ Per-integration limits (Facebook: 100/hr, Google: 50/hr)
2. ✅ Distributed across multiple workers
3. ✅ Graceful backoff if limit exceeded
4. ✅ Burst traffic (allow short bursts under limit)

### Suggested Implementation

```python
import redis
from datetime import timedelta

def check_rate_limit(integration_id: str, limit_per_hour: int) -> bool:
    redis_client = redis.Redis()
    key = f"rate_limit:{integration_id}"
    
    # Sliding window counter
    now = time.time()
    window_start = now - 3600  # 1 hour ago
    
    # Remove old requests
    redis_client.zremrangebyscore(key, 0, window_start)
    
    # Count recent requests
    count = redis_client.zcard(key)
    
    if count >= limit_per_hour:
        return False  # Rate limit exceeded
    
    # Record this request
    redis_client.zadd(key, {str(now): now})
    redis_client.expire(key, 3600)
    
    return True
```

### Acceptance Criteria

- [ ] Uses Redis for distributed coordination
- [ ] Respects per-integration rate limits
- [ ] Multiple workers coordinate correctly
- [ ] Tests prove limits enforced across workers
- [ ] Handles Redis failures gracefully

---

## Task 7: System Design - Event Ingestion Pipeline 📐

**Time**: 30-45 minutes  
**Deliverable**: Written document

### Scenario

The current event ingestion endpoint (`/api/webhook/events`) handles ~1000 events/sec. You need to scale to **100,000 events/sec**.

### Requirements

**Design a scalable ingestion pipeline**. Include:

1. **Architecture diagram** (tools: draw.io, Excalidraw, ASCII art)
2. **Technology choices** (Kafka? Kinesis? Redis Streams?)
3. **Data flow** (from webhook → storage → segments)
4. **Scaling strategy** (horizontal scaling, sharding, partitioning)
5. **Failure handling** (what if Kafka is down? How to ensure no data loss?)
6. **Monitoring** (what metrics to track?)

### Key Considerations

- Event deduplication at scale
- Ordering guarantees (or lack thereof)
- Backpressure handling
- Cost optimization

### Deliverable

**File**: `INGESTION_DESIGN.md`

We're looking for:
- Clear thinking about tradeoffs
- Realistic architecture (not over-engineered)
- Consideration of failure modes
- Understanding of distributed systems

---

## Task 8: Observability - Structured Logging 📊

### Problem

Current logging is inconsistent. Hard to trace requests across services (webhook → Celery → integration API).

### Requirements

**Add structured logging with correlation IDs**:

1. Generate `request_id` for each API request
2. Pass `request_id` to Celery tasks
3. Include `request_id` in all logs
4. Use structured logging (JSON format)

### Example

```python
# Webhook receives request
logger.info("Event received", extra={
    "request_id": "req_abc123",
    "account_id": "acme",
    "event_count": 5
})

# Celery task processes
logger.info("Segment refresh started", extra={
    "request_id": "req_abc123",
    "segment_id": "seg_xyz",
    "task_id": "celery_task_456"
})
```

### Tools

- Use `structlog` library
- Configure JSON formatter
- Add middleware to generate request IDs

### Acceptance Criteria

- [ ] All logs include `request_id`
- [ ] Request IDs propagate through async tasks
- [ ] Logs are JSON-formatted
- [ ] Easy to trace request flow

---

## 🎯 Submission Checklist

Before submitting, ensure:

- [ ] At least **4 core tasks** completed
- [ ] Code is clean and well-commented
- [ ] Tests added for new functionality
- [ ] `SOLUTION.md` explains your approach
- [ ] Code passes linting (`ruff check .`)
- [ ] Tests pass (`pytest`)
- [ ] Docker setup works (`docker-compose up`)

---

## 📤 How to Submit

1. Fork this repo or push to your own GitHub
2. Create branch: `assessment/{your-name}`
3. Implement your chosen tasks
4. Write `SOLUTION.md` covering:
   - Which tasks you completed
   - Design decisions and tradeoffs
   - What you'd do with more time
   - How to test your changes
5. Send us the repo link

---

## 💡 Evaluation Criteria

### Code Quality (30%)
- Clean, readable code
- Proper abstractions
- Type hints where appropriate
- Meaningful variable names

### Correctness (25%)
- Features work as specified
- Edge cases handled
- Tests cover critical paths

### Design & Architecture (20%)
- Appropriate patterns used
- Scalable solutions
- Consideration of tradeoffs

### Performance (15%)
- Optimized queries
- Appropriate caching
- Resource efficiency

### Testing (10%)
- Unit tests for business logic
- Integration tests for APIs
- Test coverage >70%

---

## 🆘 Getting Help

- **Questions?** Email us (we respond within 4 hours during business hours)
- **Stuck?** Document your approach and reasoning - we value thought process
- **Time limit:** We respect your time. Don't exceed 4 hours. Finish what you can.

---

**Good luck! We're excited to see your solutions.** 🚀
