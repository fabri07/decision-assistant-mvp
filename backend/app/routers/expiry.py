"""
Expiry Router - Gestión de productos con vencimiento (perecederos).
"""
from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ProductExpiry

router = APIRouter(prefix="/expiry", tags=["expiry"])


# === Schemas ===

class ProductExpiryCreate(BaseModel):
    business_id: str
    product_name: str
    batch_id: Optional[str] = None
    expiry_date: str  # YYYY-MM-DD
    quantity: int = 1
    category: Optional[str] = None  # lacteos, carnes, bebidas, etc


class ProductExpiryResponse(BaseModel):
    id: str
    business_id: str
    product_name: str
    batch_id: Optional[str]
    expiry_date: str
    quantity: int
    category: Optional[str]
    alerted: bool
    created_at: str


# === Endpoints ===

@router.post("/register", response_model=ProductExpiryResponse)
def register_expiry(
    payload: ProductExpiryCreate,
    db: Session = Depends(get_db),
):
    """Registrar producto con fecha de vencimiento."""
    try:
        expiry_date = datetime.strptime(payload.expiry_date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="Formato de fecha inválido. Usar YYYY-MM-DD")

    product = ProductExpiry(
        business_id=payload.business_id,
        product_name=payload.product_name,
        batch_id=payload.batch_id,
        expiry_date=expiry_date,
        quantity=payload.quantity,
        category=payload.category,
    )
    db.add(product)
    db.commit()
    db.refresh(product)

    return ProductExpiryResponse(
        id=product.id,
        business_id=product.business_id,
        product_name=product.product_name,
        batch_id=product.batch_id,
        expiry_date=product.expiry_date.isoformat(),
        quantity=product.quantity,
        category=product.category,
        alerted=product.alerted,
        created_at=product.created_at.isoformat() if product.created_at else "",
    )


@router.get("/list/{business_id}")
def list_expiries(
    business_id: str,
    days_ahead: int = 30,
    db: Session = Depends(get_db),
):
    """Listar productos por vencer en los próximos N días."""
    from datetime import timedelta

    threshold = date.today() + timedelta(days=days_ahead)

    products = db.query(ProductExpiry).filter(
        ProductExpiry.business_id == business_id,
        ProductExpiry.expiry_date <= threshold,
    ).order_by(ProductExpiry.expiry_date.asc()).all()

    return {
        "business_id": business_id,
        "count": len(products),
        "products": [
            {
                "id": p.id,
                "product_name": p.product_name,
                "batch_id": p.batch_id,
                "expiry_date": p.expiry_date.isoformat(),
                "quantity": p.quantity,
                "category": p.category,
                "alerted": p.alerted,
                "days_until_expiry": (p.expiry_date - date.today()).days,
            }
            for p in products
        ],
    }


@router.delete("/{expiry_id}")
def delete_expiry(
    expiry_id: str,
    db: Session = Depends(get_db),
):
    """Eliminar registro de vencimiento."""
    product = db.query(ProductExpiry).filter(ProductExpiry.id == expiry_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Registro de vencimiento no encontrado")

    db.delete(product)
    db.commit()

    return {"success": True, "message": "Registro eliminado"}
