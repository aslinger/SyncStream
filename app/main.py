import asyncio
import json
from contextlib import asynccontextmanager

# --- Telemetry Initialization ---
# Must be initialized before importing AWS clients to ensure Boto3 is patched correctly.
from app.telemetry import setup_telemetry, tracer

setup_telemetry("syncstream-service")

from fastapi import FastAPI, HTTPException
from app.models import SyncEvent
from app.aws_client import get_sqs_client, get_dynamo_client

# Constants
QUEUE_NAME = "sync-queue"
TABLE_NAME = "sync-results"


async def worker():
    """
    Background worker that continuously polls SQS for messages,
    processes them, writes results to DynamoDB, and acknowledges (deletes) the message.
    """
    sqs = get_sqs_client()
    dynamo = get_dynamo_client()

    # Resolve Queue URL once at startup
    try:
        queue_url = sqs.get_queue_url(QueueName=QUEUE_NAME)['QueueUrl']
    except Exception:
        print("Worker: Queue not found. Retrying in background...")
        return

    print("Worker: Started and listening.")

    while True:
        try:
            # Long-polling for messages (5 seconds)
            response = sqs.receive_message(
                QueueUrl=queue_url,
                MaxNumberOfMessages=1,
                WaitTimeSeconds=5
            )

            if 'Messages' in response:
                for msg in response['Messages']:
                    body = json.loads(msg['Body'])
                    payload = body.get('payload', {})

                    # Create a distinct trace for the background processing
                    with tracer.start_as_current_span("worker_process_message"):
                        # 1. Process & Persist
                        event_id = f"{payload.get('user_id', 'unknown')}_{payload.get('action', 'unknown')}"
                        dynamo.put_item(
                            TableName=TABLE_NAME,
                            Item={
                                'event_id': {'S': event_id},
                                'status': {'S': 'PROCESSED'},
                                'data': {'S': json.dumps(payload)}
                            }
                        )

                        # 2. Acknowledge (Delete)
                        sqs.delete_message(
                            QueueUrl=queue_url,
                            ReceiptHandle=msg['ReceiptHandle']
                        )

            # Yield control to event loop
            await asyncio.sleep(0.1)

        except Exception as e:
            print(f"Worker Error: {e}")
            await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages the lifecycle of the application.
    Starts the background worker on startup and cancels it on shutdown.
    """
    task = asyncio.create_task(worker())
    yield
    task.cancel()


app = FastAPI(title="SyncStream", lifespan=lifespan)


@app.post("/events", status_code=202)
async def create_event(event: SyncEvent):
    """
    Asynchronously ingests an event.
    The event is validated, pushed to SQS, and processed in the background.
    """
    sqs = get_sqs_client()

    with tracer.start_as_current_span("publish_event_logic"):
        try:
            queue_url = sqs.get_queue_url(QueueName=QUEUE_NAME)['QueueUrl']

            sqs.send_message(
                QueueUrl=queue_url,
                MessageBody=event.model_dump_json()
            )

            return {"status": "enqueued", "payload": event.payload}

        except Exception as e:
            # Log error and return 500 to client
            print(f"Publish Error: {e}")
            raise HTTPException(status_code=500, detail="Failed to enqueue event")