
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..core.dependencies import get_db, get_current_user, require_role
from ..models.product import Product
from ..schemas.product import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
)


router = APIRouter(
    prefix="/products",
    tags=["Products"],
    dependencies=[Depends(get_current_user)]
)


@router.post(
    "/",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role("admin"))]
)
def create_product(
    product_data: ProductCreate,
    db: Session = Depends(get_db)
):
    existing = db.query(Product).filter(
        Product.sku == product_data.sku
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="A product with this SKU already exists."
        )

    product = Product(**product_data.model_dump())

    db.add(product)
    db.commit()
    db.refresh(product)

    return product


@router.get("/", response_model=list[ProductResponse])
def list_products(db: Session = Depends(get_db)):
    return db.query(Product).order_by(Product.id).all()


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    return product


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    dependencies=[Depends(require_role("admin"))]
)
def update_product(
    product_id: int,
    product_data: ProductUpdate,
    db: Session = Depends(get_db)
):
    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    changes = product_data.model_dump(exclude_unset=True)

    if changes.get("sku"):
        existing = db.query(Product).filter(
            Product.sku == changes["sku"],
            Product.id != product_id
        ).first()

        if existing:
            raise HTTPException(
                status_code=409,
                detail="SKU already in use."
            )

    for field, value in changes.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)

    return product


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role("admin"))]
)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if not product or not product.is_active:
        raise HTTPException(status_code=404, detail="Product not found.")

    product.is_active = False

    db.commit()

    return None
