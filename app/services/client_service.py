from sqlalchemy.orm import Session
from app.models import Client, User
from app.schemas import ClientCreate, ClientUpdate, ClientResponse
from app.database import get_db
from fastapi import HTTPException, status


def get_clients_by_user(db: Session, user_id: str):
    return db.query(Client).filter(Client.user_id == user_id).all()


def get_client_by_id(db: Session, client_id: str, user_id: str):
    return db.query(Client).filter(Client.id == client_id, Client.user_id == user_id).first()


def create_client(db: Session, user_id: str, client_data: ClientCreate):
    db_client = Client(
        user_id=user_id,
        name=client_data.name,
        email=client_data.email,
        company=client_data.company
    )
    db.add(db_client)
    db.commit()
    db.refresh(db_client)
    return ClientResponse.model_validate(db_client)


def update_client(db: Session, client_id: str, client_data: ClientUpdate):
    db_client = db.query(Client).filter(Client.id == client_id).first()
    if not db_client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")

    for key, value in client_data.model_dump(exclude_unset=True).items():
        setattr(db_client, key, value)

    db.commit()
    db.refresh(db_client)
    return ClientResponse.model_validate(db_client)


def delete_client(db: Session, client_id: str):
    db_client = db.query(Client).filter(Client.id == client_id).first()
    if not db_client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")
    
    db.delete(db_client)
    db.commit()