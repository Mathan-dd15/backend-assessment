# Setup Verification Checklist

Use this checklist to verify the assessment is ready for candidates.

## ✅ Pre-Flight Checks

### 1. Files Present

Run this from the project root:

```bash
# Check all key files exist
test -f README.md && \
test -f TASKS.md && \
test -f ARCHITECTURE.md && \
test -f API_EXAMPLES.md && \
test -f SOLUTION_TEMPLATE.md && \
test -f docker-compose.yml && \
test -f requirements.txt && \
echo "✅ All documentation files present"

# Check fixtures
test -f fixtures/accounts.json && \
test -f fixtures/segments.json && \
test -f fixtures/integrations.json && \
echo "✅ All fixture files present"
```

---

### 2. Docker Environment

```bash
# Start services
docker-compose up -d

# Check all services are running
docker-compose ps

# Expected output:
# NAME                  STATUS
# postgres             Up
# redis                Up  
# api                  Up
# celery_worker        Up
# celery_beat          Up
```

---

### 3. Database Setup

```bash
# Run migrations
docker-compose exec api python manage.py migrate

# Load fixtures
docker-compose exec api python manage.py loaddata fixtures/accounts.json
docker-compose exec api python manage.py loaddata fixtures/segments.json
docker-compose exec api python manage.py loaddata fixtures/integrations.json

# Verify data loaded
docker-compose exec postgres psql -U cdp_user -d cdp_assessment -c \
  "SELECT COUNT(*) FROM accounts;"

# Expected: 2 accounts
```

---

### 4. API Smoke Tests

```bash
# Test event ingestion
curl -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "events": [{
      "event_type": "test_event",
      "user_id": "test_user",
      "timestamp": "2024-01-15T12:00:00Z"
    }]
  }'

# Expected: {"success": true, "processed": 1, "failed": 0}

# Test segment list
curl "http://localhost:8000/api/audience/segments/?api_key=acme_test_key_12345"

# Expected: JSON with 2 segments

# Test integrations list
curl "http://localhost:8000/api/integrations/?api_key=acme_test_key_12345"

# Expected: JSON with 2 integrations
```

---

### 5. Tests Run

```bash
# Run all tests
docker-compose exec api pytest -v

# Run specific test files
docker-compose exec api pytest cdp/tests/test_webhook.py -v
docker-compose exec api pytest cdp/tests/test_segment_engine.py -v
docker-compose exec api pytest cdp/tests/test_integrations.py -v

# Expected: Tests should run (some may be incomplete stubs)
```

---

### 6. Code Quality

```bash
# Linting
docker-compose exec api ruff check cdp/

# Expected: Some warnings OK (intentional gaps for candidates)

# Type checking
docker-compose exec api mypy cdp/ --ignore-missing-imports

# Expected: No critical errors
```

---

### 7. Celery Workers

```bash
# Check worker logs
docker-compose logs celery_worker --tail=50

# Should see:
# - Worker starting
# - Registered tasks
# - No critical errors

# Test manual task
docker-compose exec api python manage.py shell
```

In the shell:
```python
from cdp.utilities.tasks import refresh_segment_task
from cdp.domains.models import Segment

segment = Segment.objects.first()
result = refresh_segment_task.delay(str(segment.id))
print(f"Task ID: {result.id}")
```

---

## 🔍 Common Issues & Solutions

### Issue 1: Port Already in Use

**Error**: `port 8000 is already allocated`

**Solution**:
```bash
# Stop conflicting service
lsof -ti:8000 | xargs kill -9

# Or change port in docker-compose.yml
ports:
  - "8001:8000"
```

---

### Issue 2: Database Connection Error

**Error**: `could not connect to server: Connection refused`

**Solution**:
```bash
# Check Postgres is running
docker-compose ps postgres

# Restart if needed
docker-compose restart postgres

# Check logs
docker-compose logs postgres
```

---

### Issue 3: Migrations Fail

**Error**: `relation "accounts" does not exist`

**Solution**:
```bash
# Reset database
docker-compose down -v
docker-compose up -d postgres redis
sleep 5
docker-compose exec api python manage.py migrate
```

---

### Issue 4: Import Errors

**Error**: `ModuleNotFoundError: No module named 'cdp'`

**Solution**:
```bash
# Rebuild containers
docker-compose build
docker-compose up -d
```

---

## 📋 Candidate Readiness Checklist

Before sending to candidates, verify:

- [ ] README.md is clear and welcoming
- [ ] TASKS.md has specific acceptance criteria
- [ ] Docker setup works on fresh machine
- [ ] API endpoints respond correctly
- [ ] Tests run (even if some fail)
- [ ] Fixtures load successfully
- [ ] Documentation is comprehensive
- [ ] SOLUTION_TEMPLATE.md is included
- [ ] Time estimate (3-4 hours) is realistic
- [ ] No hardcoded credentials or secrets

---

## 🎯 Final Verification Script

Run this complete verification:

```bash
#!/bin/bash

echo "🚀 CDP Assessment Verification"
echo "================================"

# 1. Start services
echo "1. Starting services..."
docker-compose up -d
sleep 10

# 2. Run migrations
echo "2. Running migrations..."
docker-compose exec -T api python manage.py migrate

# 3. Load fixtures
echo "3. Loading fixtures..."
docker-compose exec -T api python manage.py loaddata fixtures/accounts.json
docker-compose exec -T api python manage.py loaddata fixtures/segments.json
docker-compose exec -T api python manage.py loaddata fixtures/integrations.json

# 4. Test API
echo "4. Testing API..."
response=$(curl -s -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{"api_key":"acme_test_key_12345","events":[{"event_type":"test"}]}')

if echo "$response" | grep -q "success"; then
  echo "✅ API is working"
else
  echo "❌ API test failed"
  exit 1
fi

# 5. Run tests
echo "5. Running tests..."
docker-compose exec -T api pytest cdp/tests/ -v --tb=short

echo ""
echo "================================"
echo "✅ Verification complete!"
echo "Assessment is ready for candidates."
```

Save as `verify_setup.sh`, make executable, and run:
```bash
chmod +x verify_setup.sh
./verify_setup.sh
```

---

## 📧 Candidate Email Template

Once verified, send this:

```
Subject: [Company] Mid-Level Backend Engineer Technical Assessment

Hi [Candidate Name],

Thanks for your interest in the Mid-Level Backend Engineer role!

For the next step, we'd like you to complete a technical assessment that 
simulates our real work building a Customer Data Platform.

📦 Repo: [your-repo-url]
⏱️  Time: 3-4 hours (flexible)
📋 Instructions: See TASKS.md

The codebase is a working CDP with intentional challenges for you to solve. 
Choose at least 4 core tasks that interest you. We value quality over quantity.

What we're looking for:
- Clean, maintainable code
- Good system design thinking
- Performance optimization
- Testing and documentation

Setup is simple:
1. Clone repo
2. Run `docker-compose up`
3. Follow TASKS.md

When done:
- Push to your fork/new repo
- Fill out SOLUTION.md
- Send us the link

Questions? Reply anytime - I'll respond within 4 hours during business hours.

Looking forward to your solution!

Best,
[Your Name]
```

---

## 🎉 You're Ready!

The assessment is:
- ✅ Tested and working
- ✅ Well documented
- ✅ Fair and challenging
- ✅ Ready for candidates

Go find some great engineers! 🚀

