import pytest
from app import app

def test_get_projects():
    client = app.test_client()
    response = client.get('/projects')
    assert response.status_code == 200

def test_get_tasks():
    client = app.test_client()
    response = client.get('/tasks')
    assert response.status_code == 200

def test_get_subtasks():
    client = app.test_client()
    response = client.get('/subtasks')
    assert response.status_code == 200