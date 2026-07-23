# Junior Backend Engineer Assessment Tasks (1-3 Years Experience)

**Estimated Time**: 2-3 hours  
**Tier**: 🟢 Junior

This assessment tests foundational skills you'll use on our CDP team: writing clean code, fixing bugs, writing tests, and implementing basic features.

---

## 📋 Task Overview

You have **7 tasks** to demonstrate your skills. We value quality over quantity - focus on doing a few tasks well rather than rushing through all of them.

### Tasks

1. **[VALIDATION] Event Validation: Add Schema Validation to Webhook**
2. **[BUG FIX] Performance: Fix N+1 Query in Segment List View**
3. **[TESTING] Unit Tests: Write Tests for Event Deduplication Logic**
4. **[INTEGRATION] Integration Stub: Implement Simple Google Ads Audience Push**
5. **[FEATURE] Segment Engine: Implement Time-Windowed Segment Rules**
6. **[RELIABILITY] Retry & Backoff: Add Exponential Backoff to API Calls**
7. **[SAFETY] Idempotency: Ensure Segment Export Can Be Retried**

---

## Task 1: Event Validation - Add Schema Validation to Webhook ⚠️ VALIDATION

### Problem

The webhook endpoint (`/api/webhook/events`) currently accepts any JSON without proper validation. This can lead to:
- Invalid events being stored
- Missing required fields
- Type errors
- Security issues

**File**: `cdp/webhook/views.py`  
**Class**: `EventIngestView.post()`

### What's Missing

```python
def post(self, request):
    # TODO: Add request validation - currently accepts any JSON!
    data = request.data  # ❌ No validation!
    
    events_data = data.get('events', [])
    for event_data in events_data:
        event_type = event_data.get('event_type')  # ❌ Could be None!
        # ...
```

### Requirements

**Add Pydantic schema validation**:

1. ✅ Create Pydantic models for request validation
2. ✅ Validate event structure (required fields, types)
3. ✅ Return clear error messages for invalid data
4. ✅ Handle validation errors gracefully

### Approach Guidance

**Think about**:
- What fields are required vs optional in the event structure?
- How should you handle invalid data types (e.g., string instead of integer)?
- What validation rules make sense for `event_type` and `api_key`?
- How can you provide clear error messages when validation fails?

### Acceptance Criteria

- [ ] Pydantic models created for request validation
- [ ] Required fields validated (api_key, event_type)
- [ ] Type validation (strings, integers, etc.)
- [ ] Clear error messages returned
- [ ] Handles invalid data gracefully

### Hints

- Use Pydantic's `Field()` for constraints (min_length, max_length)
- Use `@validator` for custom validation
- Return validation errors in a user-friendly format
- Test with invalid data to ensure errors are caught

---

## Task 2: Bug Fix - Fix N+1 Query in Segment List View 🐛

### Problem

The `SegmentListView` has an N+1 query problem. It loads all segments, then makes a separate database query for each segment's membership count.

**File**: `cdp/audience/views.py`  
**Class**: `SegmentListView.get()`

### What's Happening

```python
# BAD: N+1 query
segments = Segment.objects.filter(account=account)
for segment in segments:
    membership_count = segment.memberships.count()  # ❌ Query per segment!
```

If you have 100 segments, this makes 101 queries (1 for segments + 100 for counts)!

### Requirements

**Fix the N+1 query**:

1. ✅ Use Django's `annotate()` to get counts in a single query
2. ✅ Use `Count('memberships')` annotation
3. ✅ Access count from annotation (not `.count()`)

### Approach Guidance

**Think about**:
- How can you get the membership count for all segments in a single database query?
- What Django ORM method allows you to add aggregated data to each object?
- Once you've annotated the queryset, how do you access the count value?

### Acceptance Criteria

- [ ] Uses `annotate(Count('memberships'))`
- [ ] Uses `segment.membership_count` (not `segment.memberships.count()`)
- [ ] Query count reduced (use Django Debug Toolbar or similar)
- [ ] Tests verify fix works

### Hints

- Import `Count` from `django.db.models`
- Use `.annotate(membership_count=Count('memberships'))`
- Access count as `segment.membership_count` (not `.count()`)
- Test with multiple segments to verify single query

---

## Task 3: Unit Tests - Write Tests for Event Deduplication Logic 🧪

### Problem

The event deduplication logic exists but has no tests. We need tests to ensure it works correctly.

**File**: `cdp/webhook/views.py`  
**Function**: Event deduplication in `EventIngestView.post()`

### Current Implementation

```python
# Deduplication (INCOMPLETE IMPLEMENTATION)
idempotency_key = event_data.get('idempotency_key')
if idempotency_key:
    if Event.objects.filter(
        account=account,
        idempotency_key=idempotency_key
    ).exists():
        continue  # Skip duplicate
```

### Requirements

**Write comprehensive tests**:

1. ✅ Test that duplicate events (same idempotency_key) are skipped
2. ✅ Test that events without idempotency_key are processed
3. ✅ Test that events with different idempotency_keys are both processed
4. ✅ Test that duplicates across different accounts are allowed

### Approach Guidance

**Think about**:
- What scenarios need to be tested to ensure deduplication works correctly?
- How do you verify that a duplicate event was actually skipped (not just processed)?
- What edge cases exist (missing idempotency_key, different accounts, etc.)?

### Acceptance Criteria

- [ ] Test for duplicate events being skipped
- [ ] Test for events without idempotency_key
- [ ] Test for different idempotency_keys
- [ ] Test for cross-account duplicates
- [ ] All tests pass
- [ ] Tests are clear and well-documented

### Hints

- Use `pytest.mark.django_db` decorator
- Use `APIClient` from `rest_framework.test`
- Test both positive and negative cases
- Use descriptive test names

---

## Task 4: Integration Stub - Implement Simple Google Ads Audience Push 🔌

### Problem

The Google Ads integration client has stub methods that need basic implementation.

**File**: `cdp/integrations/google_ads.py`  
**Methods**: `create_audience()`, `add_users_to_audience()`

### What's Missing

```python
def create_audience(self, name: str, description: str) -> str:
    # TODO: Build proper Google Ads API request
    # STUB: Return fake ID for now
    fake_audience_id = f"google_ads_{name.replace(' ', '_')}"
    return fake_audience_id  # ❌ Not a real implementation
```

### Requirements

**Implement basic Google Ads API integration**:

1. ✅ Make actual HTTP request to Google Ads API
2. ✅ Create audience using API
3. ✅ Add users to audience (simplified - can use mock/stub for complex parts)
4. ✅ Handle basic errors

### Approach Guidance

**Think about**:
- How do you make HTTP requests to an external API?
- What authentication headers are needed for Google Ads API?
- How should you structure the request payload for creating an audience?
- What happens if the API call fails?

### Acceptance Criteria

- [ ] Makes actual HTTP requests (not just stubs)
- [ ] Handles API errors gracefully
- [ ] Returns proper audience ID
- [ ] Hashes emails correctly (SHA256)
- [ ] Basic error handling implemented

### Hints

- Use `self.request_with_retry()` from base class
- Google Ads requires SHA256 hashed emails
- Handle HTTP errors with try/except
- You can simplify the async job polling for this task

---

## Task 5: Segment Engine - Implement Time-Windowed Segment Rules 📅

### Problem

The segment engine doesn't properly handle time windows. It only works for "days" but not "hours" or "minutes".

**File**: `cdp/audience/engine.py`  
**Function**: `SegmentEngine._evaluate_event_rule()`

### What's Broken

```python
if timeframe:
    window_value = timeframe.get('value', 30)
    window_unit = timeframe.get('unit', 'days')
    # TODO: Calculate cutoff correctly
    cutoff = timezone.now() - timedelta(days=window_value)  # ❌ Only works for days!
    event_query = event_query.filter(timestamp__gte=cutoff)
```

### Requirements

**Implement time window calculation**:

1. ✅ Support days, hours, and minutes
2. ✅ Calculate cutoff time correctly for each unit
3. ✅ Filter events by timestamp

### Approach Guidance

**Think about**:
- How do you calculate a time in the past (e.g., 30 days ago, 5 hours ago)?
- What Python library provides time delta calculations?
- How do you filter Django querysets by timestamp?
- What should happen if an unknown time unit is provided?

### Acceptance Criteria

- [ ] Days unit works correctly
- [ ] Hours unit works correctly
- [ ] Minutes unit works correctly
- [ ] Handles unknown units gracefully
- [ ] Tests verify all time units

### Hints

- Use `timedelta(days=X)`, `timedelta(hours=X)`, `timedelta(minutes=X)`
- Calculate `cutoff = now - timedelta(...)`
- Filter with `timestamp__gte=cutoff`

---

## Task 6: Retry & Backoff - Add Exponential Backoff to API Calls 🔄

### Problem

The integration client uses fixed 2-second delays for retries, which is inefficient.

**File**: `cdp/integrations/base.py`  
**Method**: `BaseIntegrationClient.request_with_retry()`

### What's Wrong

```python
if attempt < max_retries - 1:
    time.sleep(2)  # ❌ Always 2 seconds!
    continue
```

### Requirements

**Implement exponential backoff**:

1. ✅ Calculate delay: `base_delay * (2 ** attempt)`
2. ✅ Add jitter: random value between 0 and 500ms
3. ✅ Cap maximum delay at 60 seconds

### Approach Guidance

**Think about**:
- What does "exponential backoff" mean? How does the delay increase with each retry?
- What is "jitter" and why is it important (prevents thundering herd problem)?
- How do you calculate: base_delay * (2 ** attempt)?
- What should the maximum delay be to prevent waiting too long?

### Acceptance Criteria

- [ ] Exponential backoff implemented (1s, 2s, 4s, 8s...)
- [ ] Jitter added (random 0-500ms)
- [ ] Maximum delay capped at 60 seconds
- [ ] Works for both HTTP errors and network errors

### Hints

- Import `random` module
- Formula: `base_delay * (2 ** attempt) + random(0, 0.5)`
- Use `min()` to cap at 60 seconds
- Log the wait time for debugging

---

## Task 7: Idempotency - Ensure Segment Export Can Be Retried 🔁

### Problem

If a segment export task fails and retries, it might create duplicate audiences or export users twice.

**File**: `cdp/utilities/tasks.py`  
**Function**: `sync_segment_to_integration_task()`

### What's Missing

```python
# Create or get export record for idempotency
if export_id:
    export = SegmentExport.objects.get(id=export_id)
    if export.status == 'completed':
        return {'status': 'already_completed', 'export_id': export_id}
else:
    export = SegmentExport.objects.create(...)  # ❌ Could create duplicates!
```

### Requirements

**Make exports idempotent**:

1. ✅ Check if export already completed before starting
2. ✅ Use `get_or_create()` to prevent duplicate exports
3. ✅ Reuse existing audience if already created
4. ✅ Mark export as completed after success

### Approach Guidance

**Think about**:
- What does "idempotent" mean? (An operation that can be safely retried without side effects)
- How can you check if an export was already completed?
- How do you prevent creating duplicate export records?
- How do you reuse an audience that was already created in a previous attempt?

### Acceptance Criteria

- [ ] Checks export status before processing
- [ ] Uses get_or_create to prevent duplicates
- [ ] Reuses existing audience if found
- [ ] Marks export as completed after success
- [ ] Can be retried safely without duplicates

### Hints

- Use `get_or_create()` for export record
- Check `export.status == 'completed'` before processing
- Look for existing audience before creating new one
- Use transactions for atomic updates

---

## 🎯 Submission Checklist

Before submitting, ensure:

- [ ] At least **4 tasks** completed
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
   - What you learned
   - Any challenges you faced
   - How to test your changes
5. Send us the repo link

---

## 💡 Evaluation Criteria

### Code Quality (30%)
- Clean, readable code
- Proper comments
- Meaningful variable names
- Follows Python conventions

### Correctness (30%)
- Features work as specified
- Edge cases handled
- Tests pass

### Testing (20%)
- Unit tests for new functionality
- Tests cover main scenarios
- Tests are clear and well-written

### Documentation (20%)
- Code comments where needed
- Clear commit messages
- SOLUTION.md explains approach

---

## 🆘 Getting Help

- **Questions?** Email us (we respond within 4 hours during business hours)
- **Stuck?** Document your approach - we value your thought process
- **Time limit:** We respect your time. Don't exceed 3 hours. Finish what you can.

---

## 💡 Tips for Success

1. **Start with easier tasks** (Task 2: Bug Fix, Task 3: Tests)
2. **Read the code carefully** - understand what's there before changing it
3. **Test your changes** - run the tests to verify they work
4. **Ask questions** - if something is unclear, ask!
5. **Focus on quality** - better to do 4 tasks well than 7 tasks poorly

---

**Good luck! We're excited to see your solutions.** 🚀

