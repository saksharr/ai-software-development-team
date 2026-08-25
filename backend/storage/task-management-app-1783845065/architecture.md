# Architecture: Task Management App

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Authentication | OAuth2 Password |  |
| Authorization | JWT |  |
| Email Service | Mailgun |  |
| File Storage | AWS S3 |  |
| API Documentation | Swagger UI |  |

## System Components
- **API Layer**: This layer will be responsible for handling incoming HTTP requests, validating user input, and returning responses to the client. It will be built using FastAPI, a modern, fast (high-performance), web framework for building APIs with Python 3.7+ based on standard Python type hints.
- **Service Layer**: This layer will encapsulate the business logic of the application, including task management, user authentication, and authorization. It will be implemented using Python classes and methods.
- **Data Layer**: This layer will be responsible for interacting with the database, performing CRUD (Create, Read, Update, Delete) operations, and managing data consistency. It will be implemented using SQLAlchemy, a SQL toolkit and Object-Relational Mapping (ORM) library for Python.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /users | Create user | No |
| POST | /login | User login | No |
| POST | /tasks | Create task | Yes |
| GET | /tasks | Get all tasks | Yes |
| GET | /tasks/{task_id} | Get task by ID | Yes |
| PUT | /tasks/{task_id} | Update task | Yes |
| DELETE | /tasks/{task_id} | Delete task | Yes |
| POST | /tasks/{task_id}/comments | Create comment | Yes |
| GET | /tasks/{task_id}/comments | Get all comments | Yes |
| POST | /tasks/{task_id}/attachments | Upload attachment | Yes |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | UNIQUE |
| email | VARCHAR(255) | UNIQUE |
| password | VARCHAR(255) | |
| role | VARCHAR(255) | |

### Table: tasks
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | |
| description | TEXT | |
| due_date | DATE | |
| priority | VARCHAR(255) | |
| user_id | INTEGER | FK |
| status | VARCHAR(255) | |

### Table: task_comments
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| task_id | INTEGER | FK |
| user_id | INTEGER | FK |
| comment | TEXT | |

### Table: task_attachments
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| task_id | INTEGER | FK |
| file_name | VARCHAR(255) | |
| file_path | VARCHAR(255) | |

## Security Considerations
- **Authentication**: The application will use OAuth2 Password for user authentication. Users will be required to provide a valid username and password to access the application.
- **Authorization**: The application will use JWT for authorization. Users will be issued a JWT token upon successful login, which will be required for all subsequent API requests.
- **Data Encryption**: The application will use SSL/TLS encryption to protect data in transit.
- **Input Validation**: The application will validate all user input to prevent SQL injection and cross-site scripting (XSS) attacks.

## Deployment Notes
- **Containerization**: The application will be containerized using Docker to ensure consistency and portability across different environments.
- **Orchestration**: The application will be deployed using Kubernetes to manage containerized applications and scale the application as needed.
- **Monitoring**: The application will be monitored using Prometheus and Grafana to track performance and identify potential issues.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP. This decision was made to keep the initial development simple and focused on the core features of the application.
- **ADR-002**: Use FastAPI for the backend. This decision was made to take advantage of FastAPI's high-performance capabilities and modern web framework features.
- **ADR-003**: Use SQLAlchemy for the database. This decision was made to leverage SQLAlchemy's ORM capabilities and simplify database interactions.