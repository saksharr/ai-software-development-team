# Task Management Application

## Overview
The task management application is designed to help teams manage their projects, tasks, and subtasks efficiently. The application will allow users to create projects, assign tasks and subtasks, set due dates, prioritize tasks, and assign team members.

## Features
* User registration and login functionality
* Project creation and management
* Task creation and management
* Subtask creation and management
* Label creation and assignment
* Due date setting and reminders
* Priority level setting (high, medium, low)
* Team assignment and management
* Task and subtask assignment to team members
* Real-time updates and notifications

## Quick Start
1. Clone the repository: `git clone https://github.com/your-repo/task-management-app.git`
2. Install dependencies: `pip install -r requirements.txt`
3. Run the application: `uvicorn main:app --host 0.0.0.0 --port 8000`

## Environment Variables
| Variable | Description |
| --- | --- |
| `DATABASE_URL` | Database connection URL |
| `SECRET_KEY` | Secret key for JWT authentication |

## API Overview
The API has the following endpoints:
* **POST /users**: Creates a new user.
* **GET /users**: Retrieves a list of all users.
* **GET /users/{user_id}**: Retrieves a user by ID.
* **PUT /users/{user_id}**: Updates a user.
* **DELETE /users/{user_id}**: Deletes a user.
* **POST /projects**: Creates a new project.
* **GET /projects**: Retrieves a list of all projects.
* **GET /projects/{project_id}**: Retrieves a project by ID.
* **PUT /projects/{project_id}**: Updates a project.
* **DELETE /projects/{project_id}**: Deletes a project.
* **POST /tasks**: Creates a new task.
* **GET /tasks**: Retrieves a list of all tasks.
* **GET /tasks/{task_id}**: Retrieves a task by ID.
* **PUT /tasks/{task_id}**: Updates a task.
* **DELETE /tasks/{task_id}**: Deletes a task.
* **POST /subtasks**: Creates a new subtask.
* **GET /subtasks**: Retrieves a list of all subtasks.
* **GET /subtasks/{subtask_id}**: Retrieves a subtask by ID.
* **PUT /subtasks/{subtask_id}**: Updates a subtask.
* **DELETE /subtasks/{subtask_id}**: Deletes a subtask.

## License
The task management application is licensed under the MIT License.