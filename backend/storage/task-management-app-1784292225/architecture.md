# Architecture: Task Management App

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| Asynchronous Library | asyncio | 3.9 |
| Email Library | Python's built-in smtplib | 3.9 |
| Authentication Library | PyJWT | 2.4 |
| Logging Library | Python's built-in logging | 3.9 |
| Testing Framework | Pytest | 7.1 |
| Code Analysis Tool | mypy | 0.991 |
| Code Style Checker | black | 22.6 |
| Code Formatter | black | 22.6 |

## System Components
- **API Layer**: This layer will handle incoming HTTP requests and return responses. It will be built using FastAPI, a modern, fast (high-performance), web framework for building APIs with Python 3.7+.
- **Service Layer**: This layer will contain the business logic of the application. It will be responsible for tasks such as user authentication, task creation, and collaboration. It will be built using Python classes and functions.
- **Data Layer**: This layer will handle data storage and retrieval. It will be built using SQLite, a lightweight disk-based database that doesn't require a separate server process.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /users | Create user | No |
| POST | /users/login | Login user | No |
| POST | /tasks | Create task | Yes |
| GET | /tasks | Get all tasks | Yes |
| GET | /tasks/{task_id} | Get task by ID | Yes |
| PUT | /tasks/{task_id} | Update task | Yes |
| DELETE | /tasks/{task_id} | Delete task | Yes |
| POST | /tasks/{task_id}/comments | Create comment | Yes |
| GET | /tasks/{task_id}/comments | Get all comments | Yes |
| POST | /tasks/{task_id}/attachments | Create attachment | Yes |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | NOT NULL |
| password | VARCHAR(255) | NOT NULL |
| email | VARCHAR(255) | NOT NULL |

### Table: tasks
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | NOT NULL |
| description | TEXT | NOT NULL |
| due_date | DATE | NOT NULL |
| priority | INTEGER | NOT NULL |
| user_id | INTEGER | FK |

### Table: comments
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| text | TEXT | NOT NULL |
| task_id | INTEGER | FK |
| user_id | INTEGER | FK |

### Table: attachments
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| file_name | VARCHAR(255) | NOT NULL |
| file_path | VARCHAR(255) | NOT NULL |
| task_id | INTEGER | FK |
| user_id | INTEGER | FK |

## Security Considerations
- **Authentication**: The application will use JSON Web Tokens (JWT) for user authentication. JWTs will be generated when a user logs in and will be stored in the user's session.
- **Authorization**: The application will use role-based access control (RBAC) to determine which users have access to which tasks.
- **Data Encryption**: The application will use SSL/TLS encryption to protect data in transit.
- **Input Validation**: The application will use input validation to prevent SQL injection and cross-site scripting (XSS) attacks.

## Deployment Notes
- **Containerization**: The application will be containerized using Docker to ensure consistency across environments.
- **Orchestration**: The application will be orchestrated using Kubernetes to manage scaling and deployment.
- **Monitoring**: The application will be monitored using Prometheus and Grafana to ensure performance and availability.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP. SQLite is a lightweight disk-based database that doesn't require a separate server process, making it ideal for a proof-of-concept or minimum viable product (MVP).
- **ADR-002**: Use FastAPI for the web framework. FastAPI is a modern, fast (high-performance), web framework for building APIs with Python 3.7+.
- **ADR-003**: Use PyJWT for authentication. PyJWT is a Python library for working with JSON Web Tokens (JWTs).
- **ADR-004**: Use SQLAlchemy for the ORM. SQLAlchemy is a SQL toolkit and Object-Relational Mapping (ORM) library for Python.