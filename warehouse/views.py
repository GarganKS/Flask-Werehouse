import random
from decimal import Decimal

import click
from flask import Blueprint, abort, flash, jsonify, redirect, render_template, url_for
from marshmallow import Schema, fields
from sqlalchemy import delete, func, select

from .extensions import db
from .models import Product

bp = Blueprint("warehouse", __name__, cli_group=None)

NAMES = [
    "М'яч футбольний",
    "М'яч баскетбольний",
    "Ракетка тенісна",
    "Ракетка для бадмінтону",
    "Гантелі 5 кг",
    "Скакалка",
    "Килимок для йоги",
    "Боксерські рукавиці",
    "Велошолом",
    "Футбольні бутси",
    "Штанга",
    "Обруч для хулахупа",
]
CATEGORIES = ["Футбол", "Теніс", "Фітнес", "Біг", "Йога", "Велоспорт", "Бокс"]
MATERIALS = ["Шкіра", "Пластик", "Сталь", "Гума", "Неопрен", "Карбон", "Бавовна"]
BRANDS = ["Nike", "Adidas", "Puma", "Reebok", "Wilson", "Under Armour", "Asics", "Molten"]


class ProductSchema(Schema):
    id = fields.Int()
    name = fields.Str()
    category = fields.Str()
    material = fields.Str()
    brand = fields.Str()
    price = fields.Decimal(as_string=True)


def random_product() -> Product:
    return Product(
        name=random.choice(NAMES),
        category=random.choice(CATEGORIES),
        material=random.choice(MATERIALS),
        brand=random.choice(BRANDS),
        price=(Decimal(random.randint(10000, 999999)) / 100).quantize(Decimal("0.01")),
    )


@bp.get("/")
def index():
    return redirect(url_for("warehouse.products"))


@bp.get("/products")
def products():
    items = db.session.scalars(select(Product).order_by(Product.id)).all()
    total = db.session.scalar(select(func.count(Product.id)))
    return render_template("products.html", products=items, total=total)


@bp.post("/replenish/<int:count>")
def replenish(count):
    if not 1 <= count <= 100:
        abort(400, description="Кількість має бути від 1 до 100.")

    for _ in range(count):
        db.session.add(random_product())
    db.session.commit()

    flash(f"Додано {count} нових записів")
    return redirect(url_for("warehouse.products"))


@bp.get("/api/products")
def api_products():
    items = db.session.scalars(select(Product).order_by(Product.id)).all()
    return jsonify(ProductSchema(many=True).dump(items))


@bp.get("/api/products/<int:product_id>")
def api_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return jsonify({"error": "Product not found"}), 404
    return jsonify(ProductSchema().dump(product))


@bp.cli.command("seed")
@click.option("--reset", is_flag=True, help="Видалити всі товари перед створенням.")
def seed(reset):
    count = db.session.scalar(select(func.count(Product.id)))
    if count and not reset:
        click.echo(f"Склад не порожній ({count} записів). Використайте --reset.")
        return

    if reset:
        db.session.execute(delete(Product))

    for _ in range(10):
        db.session.add(random_product())
    db.session.commit()
    click.echo("Створено 10 товарів.")
