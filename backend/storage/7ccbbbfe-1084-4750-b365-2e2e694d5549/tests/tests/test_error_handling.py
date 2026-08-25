import pytest
from library_management_system.services import book_service, member_service

def test_book_service_error():
    book = {'title': 'Test Book', 'author': 'Test Author'}
    with pytest.raises(Exception):
        book_service.add_book(book)

def test_member_service_error():
    member = {'name': 'Test Member', 'email': 'test@example.com'}
    with pytest.raises(Exception):
        member_service.add_member(member)