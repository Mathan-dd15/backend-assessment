# CDP Backend Assessment Solution

## Candidate Information

| Field          | Value                                |
| -------------- | ------------------------------------ |
| **Candidate**  | Mathan D                             |
| **Experience** | Python Backend Developer (1.8 Years) |
| **Assessment** | Junior Backend Engineer Assessment   |
| **Date**       | 23-07-2026                           |


---

# Overview

This repository contains my solution for the **Junior Backend Engineer Assessment**.

The assessment focuses on improving an existing Customer Data Platform (CDP) backend by implementing request validation, database performance optimizations, unit testing, external API integrations, retry mechanisms, and idempotent processing.

My goal was to implement clean, maintainable, and scalable solutions while following Python, Django, and REST API best practices.

---

# Tasks Completed

| Task     | Description                        | Status    |
| -------- | ---------------------------------- | --------- |
| ✅ Task 1 | Event Validation using Pydantic    | Completed |
| ✅ Task 2 | Fix N+1 Query in Segment List View | Completed |
| ✅ Task 3 | Unit Tests for Event Deduplication | Completed |
| ✅ Task 4 | Google Ads Audience Integration    | Completed |
| ✅ Task 5 | Time-Windowed Segment Rules        | Completed |
| ✅ Task 6 | Retry with Exponential Backoff     | Completed |
| ✅ Task 7 | Idempotent Segment Export          | Completed |

---

# Task 1 – Event Validation

## Objective

The webhook endpoint accepted any JSON payload without validation, which could lead to invalid data being stored in the database.

## Solution

Implemented request validation using **Pydantic**.

### Features Implemented

* Request schema validation
* Required field validation
* Type validation
* Field constraints
* Custom validation rules
* Structured validation errors

### Validated Fields

* `api_key`
* `events`
* `event_type`
* `timestamp`
* Optional metadata fields

### Error Handling

Invalid requests return descriptive HTTP 400 responses with field-level validation messages.

### Benefits

* Prevents invalid events from being stored
* Improves API reliability
* Reduces runtime errors
* Improves security by validating incoming requests

---

# Task 2 – Performance Optimization (N+1 Query)

## Problem

The Segment List API executed an additional database query for every segment to calculate membership count.

Example:

```python
for segment in segments:
    segment.memberships.count()
```

This resulted in an N+1 query problem.

## Solution

Used Django ORM aggregation with `annotate()`.

```python
from django.db.models import Count

segments = Segment.objects.filter(
    account=account
).annotate(
    membership_count=Count("memberships")
)
```

Membership count is accessed using:

```python
segment.membership_count
```

instead of

```python
segment.memberships.count()
```

### Before

* One query for segments
* One query per segment for membership count

Example:

100 segments = **101 queries**

### After

Only a **single optimized query** is executed.

### Benefits

* Faster response time
* Reduced database load
* Better scalability
* Improved ORM performance

---

# Task 3 – Unit Tests for Event Deduplication

## Objective

Ensure event deduplication logic works correctly.

## Test Cases Added

### Duplicate Event

* Same idempotency key
* Duplicate event skipped

### Event Without Idempotency Key

* Event processed normally

### Different Idempotency Keys

* Both events processed

### Different Accounts

* Same idempotency key allowed across different accounts

## Testing Framework

* pytest
* pytest-django
* Django REST Framework APIClient

### Benefits

* Prevents regression
* Improves confidence in business logic
* Ensures idempotency works correctly

---

# Task 4 – Google Ads Integration

## Objective

Replace the placeholder implementation with a functional Google Ads API integration.

## Features Implemented

* Audience creation
* User upload
* SHA256 email hashing
* HTTP request handling
* Retry support
* Basic error handling

## Workflow

```
Create Audience
      │
      ▼
Receive Audience ID
      │
      ▼
Hash Emails
      │
      ▼
Upload Users
```

### Error Handling

* Network errors
* HTTP failures
* Invalid responses
* Retry on transient failures

### Benefits

* Real API integration
* Secure user matching
* Better reliability

---

# Task 5 – Time-Windowed Segment Rules

## Problem

The segment engine only supported **days**.

## Solution

Added support for:

* Days
* Hours
* Minutes

Example:

```python
timedelta(days=value)

timedelta(hours=value)

timedelta(minutes=value)
```

Unknown time units are handled gracefully.

### Supported Examples

* Last 30 minutes
* Last 2 hours
* Last 7 days
* Last 90 days

### Benefits

* Flexible segmentation
* More accurate audience targeting
* Easier rule configuration

---

# Task 6 – Retry & Exponential Backoff

## Objective

Replace fixed retry delays with exponential backoff.

## Formula

```python
delay = min(
    base_delay * (2 ** attempt)
    + random.uniform(0, 0.5),
    60
)
```

## Features

* Exponential retry
* Random jitter
* Maximum delay cap (60 seconds)
* Retry logging

### Retry Example

| Retry | Delay              |
| ----- | ------------------ |
| 1     | ~1 second          |
| 2     | ~2 seconds         |
| 3     | ~4 seconds         |
| 4     | ~8 seconds         |
| 5     | Maximum 60 seconds |

### Benefits

* Reduces load on external services
* Prevents synchronized retries
* Improves integration reliability

---

# Task 7 – Idempotent Segment Export

## Objective

Ensure failed exports can be retried safely without creating duplicate audiences.

## Solution

Implemented:

* `get_or_create()`
* Export status verification
* Existing audience reuse
* Completion tracking

## Workflow

```
Check Export Status
        │
Completed?
        │
 ├── Yes → Return
 │
 ▼
Get or Create Export
        │
        ▼
Reuse Existing Audience
        │
        ▼
Export Users
        │
        ▼
Mark Export Completed
```

### Benefits

* Safe retries
* No duplicate audiences
* No duplicate exports
* Reliable background jobs

---

# Testing

## Unit Tests

```bash
pytest
```

## Coverage

```bash
pytest --cov=cdp
```

## Linting

```bash
ruff check .
```

---

# Project Setup

## Clone Repository

```bash
git clone https://github.com/customerlabs/engineering-backend-assessment.git

cd engineering-backend-assessment
```

## Create Virtual Environment

Windows

```bash
python -m venv .venv

.venv\Scripts\activate
```

Linux / macOS

```bash
python3 -m venv .venv

source .venv/bin/activate
```

---

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Apply Database Migrations

```bash
python manage.py migrate
```

---

## Run Development Server

```bash
python manage.py runserver
```

---

## Run Tests

```bash
pytest
```

---

## Run Linter

```bash
ruff check .
```

---

## Run Using Docker

```bash
docker-compose up
```

---

# Assumptions

* Existing database schema remains unchanged.
* Existing API contracts remain backward compatible.
* Google Ads credentials are already configured.
* Existing model relationships are correct.

---

# Challenges Faced

During implementation, I focused on:

* Understanding the existing project structure.
* Maintaining backward compatibility.
* Improving performance without changing functionality.
* Writing reusable and maintainable code.
* Ensuring reliability for retryable operations.

---

## Key Learnings

Working on this assessment helped me strengthen both my technical knowledge and my understanding of backend engineering concepts. Some of the key areas I learned and explored include:

* **Customer Data Platform (CDP) Concepts**

  * Learned how a CDP collects, stores, and processes customer events.
  * Understood how audience segmentation and event ingestion work in a backend system.

* **Pytest for Unit Testing**

  * Improved my understanding of writing unit tests using **Pytest** and **pytest-django**.
  * Learned how to test business logic such as event deduplication and idempotency.

* **Retry Mechanism with Exponential Backoff**

  * Learned how exponential backoff and jitter improve the reliability of external API integrations.
  * Understood how retry strategies help handle temporary network and service failures.


# Future Improvements

Given additional time, I would:

* Add integration tests using mocked external APIs.
* Implement structured logging.
* Optimize additional database queries.
* Improve API documentation.

---

# Technologies Used

* Python
* Django
* Django REST Framework
* Pydantic
* PostgreSQL
* Pytest
* Docker
* Google Ads API

---

# Repository Structure

```
cdp/
│
├── audience/
├── integrations/
├── utilities/
├── webhook/
├── tests/
│
├── manage.py
├── requirements.txt
└── README.md
```

---

# Design Considerations

While implementing the tasks, I focused on:

* Writing clean and readable code.
* Keeping changes minimal and maintainable.
* Following Django ORM best practices.
* Improving reliability without changing existing business logic.
* Ensuring scalability for future enhancements.

---

# Conclusion

This assessment demonstrates my understanding of backend development concepts including request validation, Django ORM optimization, unit testing, API integrations, retry mechanisms, and idempotent processing.

Although I have **1.8 years of professional experience** as a Python Backend Developer, I approached this assessment with a strong emphasis on writing clean, maintainable, and production-oriented code while following Python and Django best practices.

I enjoyed working on these challenges and appreciate the opportunity to demonstrate my backend development skills.

Thank you for taking the time to review my submission. I look forward to discussing my implementation, design decisions, and learning more about your engineering team.

---

## Contact

**Name:** Mathan D

**Email:** mathandofficial08@gmail.com

