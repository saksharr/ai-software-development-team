# Developer Guide

## Architecture
The task management application is built using a microservices architecture. The application consists of the following components:
* **API Layer**: Handles incoming requests and sends responses to the client.
* **Database Layer**: Stores and retrieves data from the database.
* **Authentication Layer**: Handles user authentication and authorization.
* **Notification Layer**: Sends reminders and notifications to users.

## Contributing
To contribute to the task management application, follow these steps:
1. Clone the repository: `git clone https://github.com/your-repo/task-management-app.git`
2. Create a new branch: `git branch feature/your-feature`
3. Make changes and commit: `git commit -m 'Your commit message'`
4. Push changes: `git push origin feature/your-feature`
5. Create a pull request: `git pull-request`

## Testing
To run the tests, use the following command: `pytest tests/`