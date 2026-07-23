# CDP Engineering Assessment

Welcome! This is a **realistic assessment** based on a customer data platform (CDP) that ingests events, builds audience segments, and syncs them to marketing platforms.

---

## ⚠️ CRITICAL: REPOSITORY CONFIDENTIALITY

**🚨 READ THIS CAREFULLY BEFORE PROCEEDING 🚨**

### This is CustomerLabs Proprietary Assessment Material

**IMPORTANT REQUIREMENTS:**

1. **📌 Fork this PRIVATE repository** - Do NOT make it public
2. **🔒 Keep your fork PRIVATE** at all times during and after the assessment
3. **✅ Grant access to `clabshr` user** on GitHub when submitting
4. **❌ NEVER push this code to any public repository**
5. **❌ NEVER share this code with anyone outside this assessment**

**Step-by-Step Workflow:**

```text
1. Fork: customerlabs/engineering-backend-assessment → YOUR_USERNAME/engineering-backend-assessment (PRIVATE)
2. Complete your assessment in your fork
3. Grant access to GitHub user: clabshr (REQUIRED)
4. Create Pull Request from your fork → customerlabs/engineering-backend-assessment
5. We review your PR and code
```

### ⚠️ Confidentiality Agreement

By proceeding with this assessment, you agree that:

- ✅ This codebase is **CustomerLabs proprietary material**
- ✅ You will **NOT** share this code publicly or with third parties
- ✅ You will **DELETE** your fork after the assessment concludes (if requested)
- ✅ Any violation of confidentiality may result in **legal action**

**This is a serious professional responsibility.** We trust you to maintain confidentiality.

### ❓ Questions About Confidentiality?

If you're unsure about any aspect of these requirements, **please ask us first** before proceeding.

---

## 🎯 What You'll Be Assessed On

This repo mirrors the architecture of a production CDP. You'll work on real challenges our team faces:

- Event ingestion and validation
- Audience segmentation with time-series data
- External API integrations with retry logic
- Multi-tenant data isolation
- Performance optimization (N+1 queries, caching, indexing)
- Background job orchestration

## 🏗️ Architecture Overview

```text
┌─────────────────┐
│   Event API     │  ← Ingests tracking events from customer websites
└────────┬────────┘
         │
    ┌────▼─────┐
    │ Postgres │  ← Stores events, accounts, segments, integrations
    └────┬─────┘
         │
┌────────▼──────────┐
│  Audience Engine  │  ← Filters events to build user segments
└────────┬──────────┘
         │
    ┌────▼────────┐
    │   Celery    │  ← Background jobs: segment refresh, API syncs
    └────┬────────┘
         │
┌────────▼──────────────┐
│ Integration Platforms │  ← Push audiences to Facebook, Google Ads, etc.
└───────────────────────┘
```

## 📂 Project Structure

```text
cdp/
├── domains/          # Account, tracking domain models
├── webhook/          # Event ingestion endpoints
├── audience/         # Segment builder, membership calculator
├── integrations/     # Facebook, Google Ads, external API clients
├── utilities/        # Retry logic, rate limiting, BigQuery helpers
└── tests/            # Pytest suite
```

## 🎓 Assessment Levels

Choose the tier that matches your experience:

### 🟢 Junior (1-3 years) - 2-3 hours

1. **Event validation**: Add schema validation to webhook endpoint
2. **Bug fix**: Fix N+1 query in segment list view
3. **Unit tests**: Write tests for event deduplication logic
4. **Integration stub**: Implement a simple Google Ads audience push
5. **Segment engine**: Implement time-windowed segment rules (e.g., "users who purchased in last 30 days")
6. **Retry & backoff**: Add exponential backoff with jitter to external API calls
7. **Idempotency**: Ensure segment export can be retried without duplicates

### 🟡 Mid (4-6 years) - 3-4 hours

1. **System design**: Design a scalable event ingestion pipeline (written doc)
2. **Privacy compliance**: Implement user deletion across events and segments
3. **Rate limit orchestration**: Handle per-integration rate limits across parallel workers
4. **Incremental sync**: Design delta-based segment membership updates
5. **Observability**: Add structured logging with correlation IDs
6. **Performance**: Add indexes and optimize slow audience membership query
7. **Multi-tenancy**: Ensure account data isolation in queries

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Git

### Quick Start (Docker - Recommended)

```bash
# 1. Start all services (Postgres, Redis, Django, Celery)
docker-compose up -d

# 2. Run migrations
docker-compose exec api python manage.py migrate

# 3. Load sample data (test accounts, segments, integrations)
docker-compose exec api python manage.py loaddata fixtures/*.json

# 4. Verify setup
docker-compose exec api pytest cdp/tests/test_webhook.py -v

# 5. API is now running at http://localhost:8000
```

### Local Development (Without Docker)

```bash
# Setup Python environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Start Postgres and Redis locally or via Docker
docker-compose up -d postgres redis

# Run migrations
python manage.py migrate

# Load fixtures
python manage.py loaddata fixtures/*.json

# Start Django server
python manage.py runserver

# In another terminal: Start Celery worker
celery -A config worker -l info
```

### Testing Your Changes

```bash
# Run all tests
docker-compose exec api pytest

# Run specific test file
docker-compose exec api pytest cdp/tests/test_segment_engine.py -v

# Run with coverage
docker-compose exec api pytest --cov=cdp --cov-report=html

# Linting
docker-compose exec api ruff check .
docker-compose exec api mypy cdp/
```

## 📋 Acceptance Criteria

Your submission will be evaluated on:

### Code Quality (10%)

- Clean, readable code following Python conventions
- Proper typing annotations
- Meaningful variable/function names
- Appropriate abstractions

### Correctness (35%)

- Features work as specified
- Edge cases handled
- Tests pass and cover critical paths

### Design & Architecture (15%)

- Appropriate use of Django patterns
- Database queries optimized
- Separation of concerns

### Testing (30%)

- Unit tests for business logic
- Integration tests for endpoints
- Proper use of fixtures and mocks

### Documentation (10%)

- Code comments where needed
- Clear commit messages
- README updates explaining your approach

## 📤 Submission

### Step-by-Step Submission Process

```mermaid
graph LR
    A[Base Repo<br/>customerlabs/engineering-backend-assessment] -->|1. Fork| B[Your Fork<br/>YOUR_USERNAME/engineering-backend-assessment<br/>PRIVATE]
    B -->|2. Clone & Work| C[Local Development]
    C -->|3. Push Changes| B
    B -->|4. Add Collaborator| D[Grant Access to<br/>clabshr]
    B -->|5. Create PR| E[Pull Request to<br/>Base Repo<br/>customerlabs/engineering-backend-assessment]
    E -->|6. We Review| F[Assessment Complete]
    
    style A fill:#e1f5ff
    style B fill:#fff3cd
    style D fill:#f8d7da
    style E fill:#d4edda
```

#### **Step 1: Fork the Base Repository** 🍴

```bash
# Go to: https://github.com/customerlabs/engineering-backend-assessment
# Click "Fork" button
# ⚠️ IMPORTANT: Keep your fork PRIVATE (Settings → Change visibility → Private)
```

Your fork URL will be:

```text
https://github.com/YOUR_USERNAME/engineering-backend-assessment (PRIVATE)
```

#### **Step 2: Clone and Work on Your Assessment** 💻

```bash
# Clone YOUR fork (not the base repo)
git clone https://github.com/YOUR_USERNAME/engineering-backend-assessment
cd engineering-backend-assessment

# Create your working branch
git checkout -b assessment/{your-name}

# Implement your chosen tier's tasks
# Commit regularly with clear, meaningful messages
git add .
git commit -m "Implement segment engine time-windowed filtering"

# Push to YOUR fork
git push origin assessment/{your-name}
```

#### **Step 3: Document Your Work** 📝

Create `SOLUTION.md` in your repository explaining:

- ✅ What you built and which tier you completed
- ✅ Design decisions and tradeoffs  
- ✅ Challenges you faced and how you solved them
- ✅ What you'd do with more time
- ✅ Total time spent on each task

#### **Step 4: Grant Access to Reviewer** ⚠️ **CRITICAL STEP**

```text
On GitHub (in YOUR fork):
1. Go to: https://github.com/YOUR_USERNAME/engineering-backend-assessment
2. Click "Settings" tab
3. Click "Collaborators" in left sidebar
4. Click "Add people" button
5. Enter username: clabshr
6. Click "Add clabshr to this repository"
```

**This step is MANDATORY** - we cannot review without access!

#### **Step 5: Create Pull Request to Base Repository** 🔄

```text
On GitHub:
1. Go to YOUR fork: https://github.com/YOUR_USERNAME/engineering-backend-assessment
2. Click "Contribute" button (or "Pull requests" tab)
3. Click "Open pull request"
4. Ensure the base repository is set correctly:
   
   Base repository: customerlabs/engineering-backend-assessment
   Base branch: review
   
   Head repository: YOUR_USERNAME/engineering-backend-assessment
   Compare branch: assessment/{your-name}

5. Title your PR: "Assessment Submission - {Your Name} - {Tier Level}"
   Example: "Assessment Submission - John Doe - Mid Level"

6. In PR description, include:
   - Which tier you completed (Junior/Mid)
   - Total time spent
   - Link to your SOLUTION.md
   - Any special notes for reviewers

7. Click "Create pull request"
```

#### **Step 6: Notify Us** 📧

Send us an email with:

- ✅ Your Pull Request URL
- ✅ Confirmation that `clabshr` has collaborator access
- ✅ Which tier you completed
- ✅ Total time spent

### ⏱️ Time Guidelines

Take the suggested time for your tier. We value **quality over rushing**.

- 🟢 Junior: 2-3 hours
- 🟡 Mid: 3-4 hours

### 🔒 Pre-Submission Checklist

**Before creating your Pull Request, verify:**

- [ ] ✅ Your fork is PRIVATE (not public)
- [ ] ✅ User `clabshr` has been added as collaborator to your fork
- [ ] ✅ All code is committed and pushed to your fork
- [ ] ✅ `SOLUTION.md` is complete and committed
- [ ] ✅ Tests are passing: `docker-compose exec api pytest`
- [ ] ✅ Code is linted: `docker-compose exec api ruff check .`
- [ ] ✅ Pull Request is created from your fork → base repo
- [ ] ✅ PR title includes your name and tier level
- [ ] ✅ Code has NOT been pushed to any public repository

## 🆘 Getting Help

- Check `TASKS.md` and `TASKS_JUNIOR.md` for detailed requirements
- See `ARCHITECTURE.md` for system design context
- Existing code has inline TODOs marking where to implement
- Questions? Email us (we'll respond within 4 hours during business hours)

## 🔒 Privacy & Data Note

This is a fictional project with no real user data. The challenges mirror real-world CDP problems but are sanitized for assessment purposes.

---

## ⚠️ Final Confidentiality Reminder

**THIS CODEBASE IS CONFIDENTIAL CUSTOMERLABS PROPERTY**

- Keep your fork PRIVATE
- Add `clabshr` user when submitting
- Never share publicly or with others
- Violations may result in legal consequences

This is a fictional project. No real user data. The challenges mirror real-world CDP problems but are sanitized for assessment purposes. We appreciate your professionalism and integrity in maintaining confidentiality.

---

**Good luck! We're excited to see your approach.** 🚀
"# backend-assessment" 
