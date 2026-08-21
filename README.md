# Atmiya — Enterprise Multi-Vendor E-Commerce Platform

[![Python](https://img.shields.io/badge/Python-3.12%20%7C%203.14-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-6.0-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.18-red?logo=django&logoColor=white)](https://www.django-rest-framework.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-7.0-DC382D?logo=redis&logoColor=white)](https://redis.io/)
[![Celery](https://img.shields.io/badge/Celery-5.6-37814A?logo=celery&logoColor=white)](https://docs.celeryq.dev/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Tests](https://img.shields.io/badge/Tests-144%20Passed-brightgreen)](file:///c:/Users/admin/Downloads/E-commerce/tests)
[![Coverage](https://img.shields.io/badge/Coverage-81.6%25-success)](file:///c:/Users/admin/Downloads/E-commerce/.coveragerc)

**Atmiya** is an enterprise-grade, multi-vendor marketplace platform engineered with Python and Django. Architected following domain-driven design, the **Service-Selector Pattern**, atomic transactional inventory locking (`select_for_update`), decoupled payment gateways, asynchronous background processing, and complete OpenAPI 3.0 REST APIs.

---

## 1. System Architecture

```mermaid
graph TD
    Client["Client Browsers / Mobile Clients"] -->|Port 80 / 443| Nginx["Nginx Reverse Proxy (Gzip, Static/Media Cache, SSL)"]
    
    subgraph CoreApplication ["Atmiya Django Web Application (Gunicorn WSGI)"]
        Router["URL Routing & Middleware (Request-ID, Timing, Security)"]
        
        subgraph LayeredArchitecture ["Layered Clean Architecture"]
            Views["Views (Class-Based & ViewSets)"]
            FormsSerializers["Forms & DRF Serializers"]
            Services["Services Layer (Mutations, Transactions, Stock Locking)"]
            Selectors["Selectors Layer (Optimized Querysets & Aggregations)"]
            Models["Django ORM Models"]
        end
        
        subgraph Subsystems ["Engine Integrations"]
            PaymentGateway["Payment Gateway Abstraction (Razorpay / Stripe / Mock)"]
            CacheLayer["Redis Cache-Aside Layer (TTL Caching)"]
            SearchEngine["Hybrid Search (Elasticsearch + ORM Fallback)"]
            InvoicePDF["ReportLab PDF Invoice Engine"]
        end
    end

    subgraph Infrastructure ["Containerized Infrastructure"]
        Postgres[("PostgreSQL 16 Relational DB")]
        RedisBroker[("Redis 7: Task Broker & Cache")]
        ESCluster[("Elasticsearch 8 Engine")]
        CeleryWorker["Celery Worker (Emails, Invoices, WebP Pipeline)"]
        CeleryBeat["Celery Beat (Periodic Auto-Cancel & Payouts)"]
    end

    Nginx --> Router
    Router --> Views
    Views --> FormsSerializers
    Views --> Selectors
    Views --> Services
    Services --> Models
    Selectors --> Models
    Models --> Postgres
    
    Services --> PaymentGateway
    Services --> CacheLayer
    Services --> SearchEngine
    Services --> RedisBroker
    
    CacheLayer --> RedisBroker
    SearchEngine --> ESCluster
    RedisBroker --> CeleryWorker
    RedisBroker --> CeleryBeat
    CeleryWorker --> Postgres
    CeleryWorker --> InvoicePDF
```

---

## 2. Key Engineering Highlights & Patterns

### 1. Service-Selector Pattern
- **Selectors (`apps/<app>/selectors/`)**: Handle pure read queries with zero side effects. Encapsulates `select_related()`, `prefetch_related()`, `.annotate()`, and `.aggregate()`, completely eliminating N+1 query bottlenecks.
- **Services (`apps/<app>/services/`)**: Handle all business mutations, validation, cross-app workflows, and database writes wrapped inside `@transaction.atomic`. Views remain ultra-thin controllers.

### 2. Concurrency Control & Atomic Stock Locking
- Prevents overselling during high-concurrency checkouts using database-level row locking via `select_for_update()`:
```python
@transaction.atomic
def reserve_stock(*, inventory_id: int, quantity: int, reference_id: str) -> Inventory:
    inventory = Inventory.objects.select_for_update().get(id=inventory_id)
    if inventory.quantity_available < quantity:
        raise ValidationError("Insufficient stock available.")
    inventory.quantity_available -= quantity
    inventory.quantity_reserved += quantity
    inventory.save(update_fields=["quantity_available", "quantity_reserved", "updated_at"])
    return inventory
```

### 3. Multi-Vendor Order Splitting & Isolation
- A single customer checkout produces **1 Parent `Order`** and multiple isolated **`SubOrder`** records (one per vendor).
- Each seller only sees and fulfills their respective `SubOrder`, protecting proprietary vendor customer data and payout margins.

### 4. Resilient Redis Caching & Invalidation
- Cache-aside strategy with automatic invalidation via Django signals upon product/category mutations.

### 5. Asynchronous Task Queue & Periodic Schedulers (Celery + Redis)
- Transactional order confirmation and vendor alert emails dispatched asynchronously upon transaction commit (`send_order_confirmation_email_task.delay(order.id)`).
- Periodic Celery Beat job (`auto_cancel_unpaid_orders_task`) auto-cancels online orders pending payment > 30 minutes, safely restoring reserved inventory units.

---

## 3. Database Entity-Relationship Diagram

```mermaid
erDiagram
    User ||--o| Vendor : "owns (if role=VENDOR)"
    User ||--o{ Address : "has multiple"
    User ||--o| Cart : "owns"
    User ||--o| Wishlist : "owns"
    User ||--o{ Order : "places"
    User ||--o{ Review : "authors"

    Vendor ||--o{ Product : "sells"
    Category ||--o{ Category : "parent/children"
    Category ||--o{ Product : "classifies"
    
    Product ||--o{ ProductImage : "has galleries"
    Product ||--o{ ProductVariant : "has variants"
    Product ||--o| Inventory : "stock record"
    ProductVariant ||--o| Inventory : "variant stock"
    Product ||--o{ Review : "receives"

    Cart ||--o{ CartItem : "contains"
    CartItem }o--|| Product : "references"
    CartItem }o--o| ProductVariant : "variant selection"

    Order ||--o{ SubOrder : "splits into"
    SubOrder }o--|| Vendor : "fulfilled by"
    SubOrder ||--o{ OrderItem : "contains items"
    OrderItem }o--|| Product : "immutable snapshot"
    Order ||--o| Payment : "settled by"
    Order ||--o| Coupon : "discount voucher"
```

---

## 4. Complete Application Structure (15 Apps)

| App Module | Responsibility & Business Domain |
|---|---|
| **`apps.accounts`** | Custom `User` model (`CUSTOMER`, `VENDOR`, `ADMIN`), email-based auth, addresses, profile management. |
| **`apps.vendors`** | Vendor onboarding, admin moderation workflow, storefront settings, seller analytics dashboard. |
| **`apps.catalog`** | Categories (hierarchical tree), products, variants, brands, multi-image WebP processing pipelines. |
| **`apps.inventory`** | Real-time stock tracking, atomic stock reservations (`select_for_update`), audit trail ledger. |
| **`apps.cart`** | Persistent shopping cart, guest session-to-user merging, item quantity updates, tax calculations. |
| **`apps.wishlist`** | Customer saved items, move-to-cart operations, REST APIs. |
| **`apps.promotions`** | Flat/percentage discount coupons, max discount caps, per-user usage limits, cart discount engine. |
| **`apps.orders`** | Multi-vendor cart split checkout, SubOrder fulfillment lifecycle, PDF invoice generation. |
| **`apps.payments`** | Gateway abstraction (`Razorpay`, `Stripe`, `Mock`), payment verification, webhook idempotency audit. |
| **`apps.reviews`** | Customer star ratings, verified purchase badge verification, helpful upvoting, seller response replies. |
| **`apps.search`** | Faceted search, autocomplete suggestions, relevance ranking, Elasticsearch + ORM fallback engine. |
| **`apps.recommendations`** | Product co-occurrence graph updates on order creation, personalized viewing history algorithms. |
| **`apps.analytics`** | Executive GMV, commission calculations, vendor leaderboard rankings, downloadable CSV reports. |
| **`apps.common`** | Base models (`TimeStampedModel`), Request-ID tracing, performance timing, security middleware, health checks. |

---

## 5. Quickstart & Installation

### Option A: Local Development

```bash
# 1. Clone repository
git clone https://github.com/your-username/atmiya-ecommerce.git
cd atmiya-ecommerce

# 2. Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env

# 5. Run migrations & seed sample marketplace data
python manage.py migrate
python manage.py seed_data

# 6. Start development server
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

---

### Option B: Docker Container Deployment

```bash
# 1. Prepare environment
cp .env.docker.example .env

# 2. Build and start all 7 containers (Web, DB, Redis, Celery Worker, Beat, Elasticsearch, Nginx)
docker compose up -d --build

# 3. View status and logs
docker compose ps
docker compose logs -f web
```

---

## 6. Automated Testing & Quality Assurance

Atmiya includes a comprehensive automated test suite powered by `pytest` and `pytest-django`:

```bash
# Run complete test suite with coverage
pytest --cov=apps --cov-report=term-missing

# Run specific test category
pytest -m e2e           # End-to-End integration tests
pytest -m unit          # Fast unit tests
pytest -m celery        # Background task tests
```

**Test Results**:
- **144 Passed Tests** (0 Failures, 0 Errors)
- **81.6% Total Code Coverage** across all applications.

---

## 7. REST API & OpenAPI 3.0 Documentation

Interactive API documentation with live execution is available via Swagger UI and ReDoc:

- **Swagger UI**: `http://127.0.0.1:8000/api/docs/`
- **ReDoc**: `http://127.0.0.1:8000/api/redoc/`
- **OpenAPI 3.0 JSON Schema**: `http://127.0.0.1:8000/api/schema/`
- **System Health Diagnostics**: `http://127.0.0.1:8000/health/`

---

## 8. Technical Interview & Architecture Q&A

<details>
<summary><b>Q1: How do you prevent race conditions and overselling during high-concurrency flash sales?</b></summary>
<br>
We use database row-level locking via Django's <code>select_for_update()</code> wrapped within an atomic database transaction. When a user begins checkout, the inventory row is locked exclusively at the database level. Other concurrent transactions are queued until the lock is released, guaranteeing that stock cannot drop below zero or be double-reserved.
</details>

<details>
<summary><b>Q2: Why use the Service-Selector pattern instead of putting logic in Django Models or Views?</b></summary>
<br>
Fat models create tight coupling and circular dependencies, while fat views are notoriously difficult to unit-test and reuse across REST APIs and HTML templates. Selectors encapsulate complex read queries and prefetch logic preventing N+1 queries. Services encapsulate database writes, validations, and third-party integrations (payments, emails), making the codebase modular, testable, and maintainable.
</details>

<details>
<summary><b>Q3: How does the multi-vendor order splitting mechanism work?</b></summary>
<br>
When a customer checks out a cart containing items from multiple sellers (e.g. Vendor A and Vendor B), the <code>create_order_from_cart</code> service creates a parent <code>Order</code> for the total amount and creates separate <code>SubOrder</code> records grouped by <code>vendor_id</code>. Each SubOrder independently computes its items subtotal, platform commission, and vendor net payout.
</details>

---

## 9. License

This project is licensed under the MIT License.
