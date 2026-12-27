import pytest


def order(**changes) -> dict:
    return {"product_id": 1, "customer": "member", "payment": "card"} | changes


def test_shop_works_with_normal_data(client):
    products = client.get("/shop/products").json()
    rating = client.get("/shop/products/1/rating")
    receipt = client.post("/shop/orders", json=order())

    assert len(products) == 3
    assert rating.json() == {"average": 4.5, "count": 4}
    assert receipt.json() == {"product": "House blend", "total": 12, "sent_to": "ada@example.com"}
    assert client.get("/incidents").json() == []


@pytest.mark.parametrize(
    ("method", "path", "body", "error_type", "function"),
    [
        ("GET", "/shop/products/3/rating", None, "ZeroDivisionError", "average_rating"),
        ("POST", "/shop/orders", order(customer="guest"), "KeyError", "send_receipt"),
        ("POST", "/shop/orders", order(payment="gift_card"), "TimeoutError", "charge"),
    ],
)
def test_shop_bug_creates_an_incident(client, method, path, body, error_type, function):
    response = client.request(method, path, json=body)

    assert response.status_code == 500
    incident = client.get(f"/incidents/{response.json()['incident_id']}").json()
    assert incident["title"] == f"{error_type} in {method} {path}"
    assert incident["evidence"]["location"].startswith("app/routers/shop.py:")
    assert incident["evidence"]["location"].endswith(f"({function})")


def test_unknown_product_is_not_an_incident(client):
    assert client.get("/shop/products/99/rating").status_code == 404
    assert client.post("/shop/orders", json=order(product_id=99)).status_code == 404
    assert client.get("/incidents").json() == []
