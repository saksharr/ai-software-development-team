from sqlalchemy import Column, String
from sqlalchemy.sql import func
from app.models.base import Base

class Hello(Base):
    '''Hello model'''
    __tablename__ = 'hello'

    id = Column(Integer, primary_key=True)
    message = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self) -> str:
        return f'Hello(id={self.id}, message={self.message})'

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'message': self.message,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
