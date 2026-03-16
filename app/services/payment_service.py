from sqlalchemy.orm import Session
from app.models import Payment, Invoice
from app.schemas import PaymentCreate, PaymentResponse
from app.database import get_db
from app.config import settings
import stripe
from fastapi import HTTPException, status


def handle_stripe_webhook(payload: bytes, sig_header: str):
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        return session
    return None


def record_payment(db: Session, payment_data: PaymentCreate) -> PaymentResponse:
    db_payment = Payment(
        invoice_id=payment_data.invoice_id,
        user_id=payment_data.user_id,
        stripe_session_id=payment_data.stripe_session_id,
        amount=payment_data.amount
    )
    db.add(db_payment)
    db.commit()
    db.refresh(db_payment)
    return PaymentResponse.model_validate(db_payment)


def mark_invoice_paid(db: Session, invoice_id: str):
    db_invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not db_invoice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    
    db_invoice.status = "paid"
    db.commit()
    db.refresh(db_invoice)
    return db_invoice


def get_payments_by_user(db: Session, user_id: str):
    return db.query(Payment).filter(Payment.user_id == user_id).all()


def get_payment_by_id(db: Session, payment_id: str, user_id: str):
    return db.query(Payment).filter(
        Payment.id == payment_id,
        Payment.user_id == user_id
    ).first()