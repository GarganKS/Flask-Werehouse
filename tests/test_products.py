from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from warehouse.extensions import db
from warehouse.models import Product


def add_product(name="Ракетка тенісна", price=Decimal("49.90"), **overrides):
    data = {
        "name": name,
        "category": "Теніс",
        "material": "Карбон",
        "brand": "Wilson",
        "price": price,
    }
    data.update(overrides)
    product = Product(**data)
    db.session.add(product)
    db.session.commit()
    return product


def product_count():
    return db.session.scalar(select(func.count(Product.id)))


def test_empty_products(client):
    response = client.get("/products")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Склад порожній" in html
    assert "Усього товарів: 0" in html


def test_product_shown_with_price(client):
    add_product()
    response = client.get("/products")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Ракетка тенісна" in html
    assert "49.90" in html


def test_replenish_post_adds_records_and_redirects(client):
    response = client.post("/replenish/5")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/products")
    assert product_count() == 5

    page = client.get("/products").get_data(as_text=True)
    assert "Додано 5 нових записів" in page


def test_replenish_get_returns_405(client):
    response = client.get("/replenish/5")
    assert response.status_code == 405
    assert product_count() == 0


@pytest.mark.parametrize("count", [0, 101])
def test_replenish_out_of_range_returns_400(client, count):
    response = client.post(f"/replenish/{count}")
    assert response.status_code == 400
    assert product_count() == 0


def test_replenish_negative_count_returns_404(client):
    response = client.post("/replenish/-1")
    assert response.status_code == 404
    assert product_count() == 0


def test_product_name_is_escaped(client):
    add_product(name="<script>alert(1)</script>")
    html = client.get("/products").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_api_products_returns_price_as_string(client):
    add_product()
    response = client.get("/api/products")
    assert response.status_code == 200
    data = response.get_json()
    assert data[0]["price"] == "49.90"
    assert isinstance(data[0]["price"], str)
    assert data[0]["name"] == "Ракетка тенісна"
    assert "Ракетка" in response.get_data(as_text=True)


def test_api_missing_product_returns_json_404(client):
    response = client.get("/api/products/999")
    assert response.status_code == 404
    assert response.is_json
    assert response.get_json() == {"error": "Product not found"}


def test_seed_twice_does_not_duplicate_and_reset(app):
    runner = app.test_cli_runner()

    first = runner.invoke(args=["seed"])
    assert first.exit_code == 0
    assert product_count() == 10

    second = runner.invoke(args=["seed"])
    assert second.exit_code == 0
    assert "Склад не порожній" in second.output
    assert product_count() == 10

    reset = runner.invoke(args=["seed", "--reset"])
    assert reset.exit_code == 0
    assert product_count() == 10


def test_check_constraint_rejects_negative_price(app):
    with pytest.raises(IntegrityError):
        add_product(price=Decimal("-1.00"))
    db.session.rollback()
