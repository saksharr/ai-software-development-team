import pytest
from app.services.task_service import get_task

def test_get_task_valid_id():
    task_id = 1
    result = get_task(task_id)
    assert result is not None

def test_get_task_none_id():
    task_id = None
    result = get_task(task_id)
    assert result is None

def test_get_task_invalid_id():
    task_id = 'invalid'
    result = get_task(task_id)
    assert result is None