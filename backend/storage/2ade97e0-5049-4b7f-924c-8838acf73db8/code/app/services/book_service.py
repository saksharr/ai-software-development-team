from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Book

engine = create_engine('sqlite:///library.db')
Session = sessionmaker(bind=engine)

async def get_book(book_id):
    if book_id is None:
        raise ValueError('Book ID cannot be null')
    session = Session()
    book = session.query(Book).filter_by(id=book_id).first()
    session.close()
    return book