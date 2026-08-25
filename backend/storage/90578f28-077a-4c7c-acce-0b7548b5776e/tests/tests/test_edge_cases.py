import pytest
from library_management_system.services import book_service, member_service

def test_empty_book_title():
    book = {'title': '', 'author': 'Test Author'}
    with pytest.raises(ValueError):
        book_service.add_book(book)

def test_empty_member_name():
    member = {'name': '', 'email': 'test@example.com'}
    with pytest.raises(ValueError):
        member_service.add_member(member)

def test_invalid_book_author():
    book = {'title': 'Test Book', 'author': 123}
    with pytest.raises(TypeError):
        book_service.add_book(book)

def test_invalid_member_email():
    member = {'name': 'Test Member', 'email': 123}
    with pytest.raises(TypeError):
        member_service.add_member(member)