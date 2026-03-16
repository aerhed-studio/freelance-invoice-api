from sqlalchemy.orm import Session
from app.models import Invoice, InvoiceItem, Client, User
from app.schemas import (
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceResponse,
    InvoiceSendResponse
)
from app.database import get_db
from app.config import settings
import stripe
from fastapi import HTTPException, status


def get_invoices_by_user(db: Session, user_id: str):
    return db.query(Invoice).filter(Invoice.user_id == user_id).all()


def get_invoice_by_id(db: Session, invoice_id: str, user_id: str):
    return db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.user_id == user_id
    ).first()


def create_invoice_with_items(db: Session, user_id: str, invoice_data: InvoiceCreate):
    # Create the invoice
    db_invoice = Invoice(
        user_id=user_id,
        client_id=invoice_data.client_id,
        due_date=invoice_data.due_date
    )
    db.add(db_invoice)
    db.flush()  # Get the ID before committing

    # Add items to the invoice
    for item_data in invoice_data.items:
        db_item = InvoiceItem(
            invoice_id=db_invoice.id,
            description=item_data.description,
            quantity=item_data.quantity,
            unit_price=item_data.unit_price
        )
        db.add(db_item)

    db.commit()
    db.refresh(db_invoice)
    
    # Return the full invoice with items
    return get_invoice_by_id(db, db_invoice.id, user_id)


def update_invoice(db: Session, invoice_id: str, invoice_data: InvoiceUpdate):
    db_invoice = get_invoice_by_id(db, invoice_id, invoice_data.user_id)
    if not db_invoice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    # Update fields
    update_fields = invoice_data.model_dump(exclude_unset=True, exclude={'items'})
    for key, value in update_fields.items():
        setattr(db_invoice, key, value)

    if invoice_data.items is not None:
        # Delete existing items
        db.query(InvoiceItem).filter(InvoiceItem.invoice_id == invoice_id).delete()
        
        # Add new items
        for item_data in invoice_data.items:
            db_item = InvoiceItem(
                invoice_id=invoice_id,
                description=item_data.description,
                quantity=item_data.quantity,
                unit_price=item_data.unit_price
            )
            db.add(db_item)

    db.commit()
    db.refresh(db_invoice)
    return db_invoice


def delete_invoice(db: Session, invoice_id: str, user_id: str):
    db_invoice = get_invoice_by_id(db, invoice_id, user_id)
    if not db_invoice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    
    db.delete(db_invoice)
    db.commit()


def calculate_total(items: list) -> float:
    total = 0.0
    for item in items:
        total += item.quantity * item.unit_price
    return round(total, 2)


def create_stripe_checkout_session(invoice_id: str, amount: float):
    stripe.api_key = settings.STRIPE_SECRET_KEY

    session = stripe.checkout.Session.create(
        payment_method_types=['card'],
        line_items=[{
            'price_data': {
                'currency': 'usd',
                'product_data': {
                    'name': f'Invoice #{invoice_id}',
                },
                'unit_amount': int(amount * 100),  # Convert to cents
            },
            'quantity': 1,
        }],
        mode='payment',
        success_url=f"{settings.FRONTEND_URL}/payments/success?session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{settings.FRONTEND_URL}/payments/cancel",
    )

    return session.url