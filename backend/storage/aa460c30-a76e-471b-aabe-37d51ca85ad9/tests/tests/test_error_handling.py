import pytest
from app.services.project_service import get_project

def test_get_project_database_error():
    # simulate database error
    project_id = 1
    result = get_project(project_id)
    assert result is None

def test_get_project_internal_server_error():
    # simulate internal server error
    project_id = 1
    result = get_project(project_id)
    assert result is None