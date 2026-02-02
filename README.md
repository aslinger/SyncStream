# SyncStream: Asynchronous Event Ingestion System

**SyncStream** is a reference implementation of a fault-tolerant event ingestion pipeline. It demonstrates the **"Reliable Worker"** pattern by decoupling high-throughput HTTP ingestion from database writes using a message queue.

This project serves as a technical proof of concept for building scalable distributed systems using Python (FastAPI), AWS Services (simulated via LocalStack), and OpenTelemetry for observability.

---

## 🏗 Architecture & Design Decisions

### 1. Decoupling with SQS (Load Leveling)
**Decision:** The API does not write directly to the database. Instead, it pushes a lightweight message to **Amazon SQS**.
* **Reasoning:** This allows the API to respond immediately (`202 Accepted`) with low latency. If the database slows down or crashes, the API remains responsive, and messages buffer in the queue until the backend recovers.

### 2. The "Reliable Worker" Pattern
**Decision:** The background worker follows a strict **Process → Persist → Delete** order.
* **Reasoning:** This ensures **At-Least-Once Delivery**. If the worker crashes after writing to DynamoDB but before deleting the message, the message reappears in the queue after the visibility timeout. The system is designed to handle these potential duplicate processes safely.

### 3. Observability
**Decision:** Full **OpenTelemetry** instrumentation is implemented throughout the stack.
* **Reasoning:** The project includes end-to-end tracing (Trace ID propagation) from the HTTP Request → SQS Queue → Background Worker → DynamoDB, allowing for precise latency analysis and debugging of asynchronous flows.

---

## 🛠 Tech Stack

* **Language:** Python 3.12
* **API Framework:** FastAPI
* **Infrastructure:** Docker & Docker Compose
* **Cloud Simulation:** LocalStack (SQS, DynamoDB)
* **Observability:** Jaeger & OpenTelemetry
* **Dependency Management:** Poetry

---

## 🚀 Quick Start

### Prerequisites
* **Docker** & **Docker Compose**
* **Python 3.10+** (with `poetry` installed)

### 1. Start Infrastructure
Run the complete stack (LocalStack, Jaeger) in containers:
```bash
docker-compose up -d
```
*Note: Wait ~10 seconds for LocalStack to initialize SQS and DynamoDB resources.*

### 2. Install Dependencies
```bash
poetry install
```
### 3. Run the Application
```bash
poetry run python -m uvicorn app.main:app --reload
```
The API is now running at http://localhost:8000.

## ✅ Verification & Testing

### 1. End-to-End Test
Run the included test script to generate traffic and assert the API response:

```bash
poetry run python -m tests.test_api
```
Alternatively, run with pytest:
```bash
poetry run python -m pytest
```
### 2. Verify Database Persistence
Verify the worker processed the message by scanning the local DynamoDB:
```bash
docker exec -it syncstream-localstack-1 awslocal dynamodb scan --table-name sync-results
```
*Expected Output: A record with `"status": "PROCESSED"`.*

### 3. View Distributed Traces
Open Jaeger at **[http://localhost:16686](http://localhost:16686)**.

1. Select Service: `syncstream-service`.
2. Click **Find Traces**.
3. Select a trace to view the full lifecycle span:
    * `POST /events` (API Layer)
    * `SQS SendMessage` (Async Handoff)
    * `worker_process_message` (Background Processing)
    * `DynamoDB PutItem` (Persistence)
## 🔮 Future Improvements
* **Dead Letter Queue (DLQ):** Configure SQS to move messages that fail processing multiple times to a DLQ.
* **Service Separation:** Move the `worker()` function into a dedicated process to scale the API and Workers independently.
* **Idempotency:** Implement a conditional write to DynamoDB to prevent duplicate processing of the same `event_id`.