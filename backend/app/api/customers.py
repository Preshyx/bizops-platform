
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..models.customer import Customer
from ..schemas.customer import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse,
)
from ..core.dependencies import get_current_user, require_role
from ..models.user import User


router = APIRouter(prefix="/customers", tags=["Customers"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post(
    "/",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED
)
def create_customer(
    customer_data: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if customer_data.email:
        existing = db.query(Customer).filter(
            Customer.email == customer_data.email
        ).first()

        if existing:
            raise HTTPException(
                status_code=409,
                detail="A customer with this email already exists."
            )

    customer = Customer(**customer_data.model_dump())

    db.add(customer)
    db.commit()
    db.refresh(customer)

    return customer


@router.get("/", response_model=list[CustomerResponse])
def list_customers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Customer).order_by(Customer.id).all()


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")

    return customer


@router.patch("/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: int,
    customer_data: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")

    changes = customer_data.model_dump(exclude_unset=True)

    if changes.get("email"):
        existing = db.query(Customer).filter(
            Customer.email == changes["email"],
            Customer.id != customer_id
        ).first()

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Email already in use."
            )

    for field, value in changes.items():
        setattr(customer, field, value)

    db.commit()
    db.refresh(customer)

    return customer


@router.delete(
    "/{customer_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if not customer or not customer.is_active:
        raise HTTPException(status_code=404, detail="Customer not found.")

    customer.is_active = False
    db.commit()

    return None
