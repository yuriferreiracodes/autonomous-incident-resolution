"""Endpoints that fail on purpose, to create test incidents."""

import logging

from fastapi import APIRouter

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/errors", tags=["errors"])


@router.post("/division")
def trigger_division_error():
    total = 10
    count = 0
    logger.info("Calculating the average of %s orders", count)
    return {"average": total / count}


@router.post("/missing-key")
def trigger_missing_key_error():
    customer = {"id": 42, "name": "Ada"}
    logger.info("Sending a receipt to customer %s", customer["id"])
    return {"sent_to": customer["email"]}


@router.post("/timeout")
def trigger_timeout_error():
    logger.info("Calling the payment service")
    raise TimeoutError("The payment service did not answer in 5 seconds")
