import pytest
from app.models.base import Base
from app.models.hello import Hello

def test_base_model():
    assert isinstance(Base, type)

def test_hello_model():
    hello = Hello(message='Hello World')
    assert hello.message == 'Hello World'
    assert hello.id is None
    assert hello.created_at is None