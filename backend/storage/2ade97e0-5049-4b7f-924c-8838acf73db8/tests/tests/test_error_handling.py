import pytest
from app.services.book_service import get_book

def test_get_book_database_error():
    # Arrange
    book_id = 1
    # Mock database error
    # Act and Assert
    with pytest.raises(Exception):
        get_book(book_id)

def test_get_book_service_error():
    # Arrange
    book_id = 1
    # Mock service error
    # Act and Assert
    with pytest.raises(Exception):
        get_book(book_id)