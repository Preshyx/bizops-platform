
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from ..core.dependencies import get_db, get_current_user
from ..models.customer import Customer
from ..models.product import Product
from ..models.order import Order, OrderItem
from ..schemas.order import (
    OrderCreate,
    OrderUpdate,
    OrderResponse,
)


router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
    dependencies=[Depends(get_current_user)]
)


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(order_data: OrderCreate, db: Session = Depends(get_db)):
    try:
        customer = db.query(Customer).filter(
            Customer.id == order_data.customer_id,
            Customer.is_active.is_(True)
        ).first()

        if not customer:
            raise HTTPException(status_code=404, detail="Active customer not found.")

        product_ids = [item.product_id for item in order_data.items]

        if len(product_ids) != len(set(product_ids)):
            raise HTTPException(
                status_code=400,
                detail="A product can only appear once in an order. Combine its quantities."
            )

        products = {}

        for item in order_data.items:
            product = db.query(Product).filter(
                Product.id == item.product_id,
                Product.is_active.is_(True)
            ).with_for_update().first()

            if not product:
                raise HTTPException(
                    status_code=404,
                    detail=f"Active product {item.product_id} not found."
                )

            if product.stock_quantity < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for {product.name}."
                )

            products[item.product_id] = product

        order = Order(
            customer_id=customer.id,
            status="pending",
            total_amount=Decimal("0.00")
        )

        db.add(order)
        db.flush()

        total = Decimal("0.00")

        for item in order_data.items:
            product = products[item.product_id]

            unit_price = product.price
            subtotal = unit_price * item.quantity

            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=item.quantity,
                unit_price=unit_price,
                subtotal=subtotal
            )

            product.stock_quantity -= item.quantity
            order.items.append(order_item)

            total += subtotal

        order.total_amount = total

        db.commit()
        db.refresh(order)

        return db.query(Order).options(
            joinedload(Order.items)
        ).filter(Order.id == order.id).first()

    except Exception:
        db.rollback()
        raise


@router.get("/", response_model=list[OrderResponse])
def list_orders(db: Session = Depends(get_db)):
    return db.query(Order).options(
        joinedload(Order.items)
    ).order_by(Order.id).all()


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).options(
        joinedload(Order.items)
    ).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    return order


@router.patch("/{order_id}", response_model=OrderResponse)
def update_order(
    order_id: int,
    order_data: OrderUpdate,
    db: Session = Depends(get_db)
):
    try:
        order = db.query(Order).filter(
            Order.id == order_id
        ).with_for_update().first()

        if not order:
            raise HTTPException(status_code=404, detail="Order not found.")

        allowed_transitions = {
            "pending": {"processing", "cancelled"},
            "processing": {"shipped", "cancelled"},
            "shipped": {"delivered"},
            "delivered": set(),
            "cancelled": set()
        }

        new_status = order_data.status

        if new_status == order.status:
            return db.query(Order).options(
                joinedload(Order.items)
            ).filter(Order.id == order.id).first()

        if new_status not in allowed_transitions[order.status]:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot change order status from {order.status} to {new_status}."
            )

        if new_status == "cancelled":
            for item in order.items:
                product = db.query(Product).filter(
                    Product.id == item.product_id
                ).with_for_update().first()

                if product:
                    product.stock_quantity += item.quantity

        order.status = new_status

        db.commit()

        return db.query(Order).options(
            joinedload(Order.items)
        ).filter(Order.id == order.id).first()

    except Exception:
        db.rollback()
        raise
