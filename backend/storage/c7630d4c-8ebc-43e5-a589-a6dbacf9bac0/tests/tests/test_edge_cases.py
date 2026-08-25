import pytest
from app.models.hello import Hello

def test_empty_message():
    hello = Hello(message='')
    assert hello.message == ''

def test_invalid_message():
    with pytest.raises(TypeError):
        Hello(message=123)