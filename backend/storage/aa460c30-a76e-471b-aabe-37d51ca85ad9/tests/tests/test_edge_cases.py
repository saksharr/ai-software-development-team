import pytest
from app.services.project_service import get_project

def test_get_project_empty_input():
    project_id = ''
    result = get_project(project_id)
    assert result is None

def test_get_project_invalid_data():
    project_id = [1, 2, 3]
    result = get_project(project_id)
    assert result is None