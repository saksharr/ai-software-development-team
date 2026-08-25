import pytest
from app.services.book_service import get_book

def test_get_book_empty_input():
    # Arrange
    book_id = ''
    # Act and Assert
    with pytest.raises(ValueError):
        get_book(book_id)

def test_get_book_invalid_data():
    # Arrange
    book_id = [1, 2, 3]
    # Act and Assert
    with pytest.raises(TypeError):
        get_book(book_id)