import pytest
from library_management_system.services import book_service, member_service

def test_book_not_found():
    book_id = 999
    with pytest.raises(ValueError):
        book_service.remove_book(book_id)

def test_member_not_found():
    member_id = 999
    with pytest.raises(ValueError):
        member_service.remove_member(member_id)