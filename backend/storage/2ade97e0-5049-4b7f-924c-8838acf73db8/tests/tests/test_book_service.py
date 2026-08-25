import pytest
from app.services.book_service import get_book

def test_get_book_valid_id():
    # Arrange
    book_id = 1
    # Act
    result = get_book(book_id)
    # Assert
    assert result is not None

def test_get_book_null_id():
    # Arrange
    book_id = None
    # Act and Assert
    with pytest.raises(ValueError):
        get_book(book_id)

def test_get_book_invalid_id():
    # Arrange
    book_id = 'invalid'
    # Act and Assert
    with pytest.raises(TypeError):
        get_book(book_id)