import pytest
from library_management_system.services import book_service, member_service

def test_add_book():
    book = {'title': 'Test Book', 'author': 'Test Author'}
    assert book_service.add_book(book) == True

def test_remove_book():
    book_id = 1
    assert book_service.remove_book(book_id) == True

def test_add_member():
    member = {'name': 'Test Member', 'email': 'test@example.com'}
    assert member_service.add_member(member) == True

def test_remove_member():
    member_id = 1
    assert member_service.remove_member(member_id) == True