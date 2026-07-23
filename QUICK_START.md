# 🚀 Quick Start Guide

Get the assessment running in under 5 minutes.

---

## For Candidates: 3 Steps to Start

```bash
# 1. Start everything
docker-compose up -d

# 2. Setup database
Do database migrations and then load data from fixtures using this command.
docker-compose exec api python manage.py loaddata fixtures/*.json

# 3. Run tests to verify
docker-compose exec api pytest cdp/tests/test_webhook.py::TestEventIngest::test_ingest_single_event_success -v
```

**API is now running at**: http://localhost:8000

**Next**: Read `TASKS.md` and pick 4+ tasks to complete.

---

## Test API is Working

```bash
# Ingest a test event
curl -X POST http://localhost:8000/api/webhook/events/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "acme_test_key_12345",
    "events": [{"event_type": "test", "user_id": "user_1"}]
  }'

# Should return: {"success": true, "processed": 1, "failed": 0}
```

---

## File Map

| Want to... | Read this... |
|-----------|-------------|
| Understand tasks | `TASKS.md` |
| See architecture | `ARCHITECTURE.md` |
| Test APIs | `API_EXAMPLES.md` |
| Submit solution | `SOLUTION_TEMPLATE.md` |

---

## Key Test Accounts

From `fixtures/accounts.json`:

| Account | API Key |
|---------|---------|
| Acme Corp | `acme_test_key_12345` |
| Beta Inc | `beta_test_key_67890` |

---

## Common Commands

```bash
# View logs
docker-compose logs -f api
docker-compose logs -f celery_worker

# Run tests
docker-compose exec api pytest                          # All tests
docker-compose exec api pytest cdp/tests/test_webhook.py  # Specific file

# Check code
docker-compose exec api ruff check cdp/
docker-compose exec api mypy cdp/

# Database shell
docker-compose exec postgres psql -U cdp_user -d cdp_assessment

# Django shell
docker-compose exec api python manage.py shell

# Restart services
docker-compose restart
```

---

## Troubleshooting

**Port 8000 in use?**
```bash
docker-compose down
lsof -ti:8000 | xargs kill -9
docker-compose up -d
```

**Database issues?**
```bash
docker-compose down -v  # ⚠️  Deletes data
docker-compose up -d
# Re-run migrations and fixtures
```

**Import errors?**
```bash
docker-compose build --no-cache
docker-compose up -d
```

---

## Your Workflow

```
1. Pick tasks from TASKS.md
   ↓
2. Write code
   ↓
3. Write tests
   ↓
4. Verify with pytest
   ↓
5. Document in SOLUTION.md
   ↓
6. Submit!
```

---

**Questions?** Check full README.md or ARCHITECTURE.md

**Stuck?** That's OK - document your approach and reasoning in SOLUTION.md

**Time limit?** 3-4 hours recommended. Quality over quantity!

---

Good luck! 🎯

