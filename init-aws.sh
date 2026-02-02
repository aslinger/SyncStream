#!/bin/bash
echo "Initializing LocalStack resources..."

awslocal sqs create-queue --queue-name sync-events-queue

awslocal dynamodb create-table \
    --table-name sync-results \
    --attribute-definitions AttributeName=event_id,AttributeType=S \
    --key-schema AttributeName=event_id,KeyType=HASH \
    --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5

echo "Resources created."