"""A small demo shop. It works, but it has three real bugs for the dashboard to catch.

The bugs are not marked in the code below: the evidence shows the code around the error,
so a comment would give the answer to the AI.
"""

import logging
from typing import Literal

from fastapi import APIRouter, HTTPException
from opentelemetry import trace
from pydantic import BaseModel

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)
router = APIRouter(prefix="/shop", tags=["shop"])

PRODUCTS = {
    1: {"id": 1, "name": "House blend", "price": 12, "ratings": [5, 4, 5, 4]},
    2: {"id": 2, "name": "Dark roast", "price": 14, "ratings": [4, 3, 5]},
    3: {"id": 3, "name": "New harvest", "price": 18, "ratings": []},
}

CUSTOMERS = {
    "member": {"name": "Ada", "email": "ada@example.com"},
    "guest": {"name": "Guest"},
}

PAYMENT_TIMEOUT_SECONDS = 5
# Simulated: how long each payment provider takes to answer
PROVIDER_SECONDS = {"card": 1, "gift_card": 30}


class Order(BaseModel):
    product_id: int
    customer: Literal["member", "guest"]
    payment: Literal["card", "gift_card"]


class Product(BaseModel):
    id: int
    name: str
    price: int


class Rating(BaseModel):
    average: float
    count: int


class Receipt(BaseModel):
    product: str
    total: int
    sent_to: str


def find_product(product_id: int) -> dict:
    if product_id not in PRODUCTS:
        raise HTTPException(status_code=404, detail="Product not found")
    return PRODUCTS[product_id]


@tracer.start_as_current_span("average_rating")
def average_rating(ratings: list[int]) -> float:
    logger.info("Calculating the average of %s ratings", len(ratings))
    return round(sum(ratings) / len(ratings), 1)


@tracer.start_as_current_span("charge")
def charge(payment: str, total: int) -> None:
    logger.info("Charging $%s with %s", total, payment)
    if PROVIDER_SECONDS[payment] > PAYMENT_TIMEOUT_SECONDS:
        raise TimeoutError(
            f"The {payment} provider did not answer in {PAYMENT_TIMEOUT_SECONDS} seconds"
        )


@tracer.start_as_current_span("send_receipt")
def send_receipt(customer: dict, product: dict) -> Receipt:
    logger.info("Sending the receipt to %s", customer["name"])
    email = customer["email"]
    return Receipt(product=product["name"], total=product["price"], sent_to=email)


@router.get("/products")
def list_products() -> list[Product]:
    return [Product(**product) for product in PRODUCTS.values()]


@router.get("/products/{product_id}/rating")
def get_rating(product_id: int) -> Rating:
    ratings = find_product(product_id)["ratings"]
    return Rating(average=average_rating(ratings), count=len(ratings))


@router.post("/orders")
def create_order(order: Order) -> Receipt:
    product = find_product(order.product_id)
    charge(order.payment, product["price"])
    return send_receipt(CUSTOMERS[order.customer], product)
