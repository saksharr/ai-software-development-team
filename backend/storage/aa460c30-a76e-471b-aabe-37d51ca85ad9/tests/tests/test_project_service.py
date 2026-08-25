import pytest
from app.services.project_service import get_project

def test_get_project_valid_id():
    project_id = 1
    result = get_project(project_id)
    assert result is not None

def test_get_project_none_id():
    project_id = None
    result = get_project(project_id)
    assert result is None

def test_get_project_invalid_id():
    project_id = 'invalid'
    result = get_project(project_id)
    assert result is None