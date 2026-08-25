# Architecture: Task Management App

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| Frontend | React | 18.2 |
| Authentication | OAuth2 Password Flow |  |
| Email Service | SendGrid |  |
| Task Queue | Celery | 5.2 |

## System Components
- **API Layer**: This layer will be responsible for handling incoming HTTP requests, validating user input, and returning responses. It will be implemented using FastAPI.
- **Service Layer**: This layer will contain the business logic of the application, including project and task management. It will be implemented using Python classes and methods.
- **Data Layer**: This layer will be responsible for interacting with the database, including creating, reading, updating, and deleting data. It will be implemented using SQLAlchemy.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /projects | Create project | Bearer Token |
| GET | /projects | Get all projects | Bearer Token |
| GET | /projects/{project_id} | Get project by ID | Bearer Token |
| PUT | /projects/{project_id} | Update project | Bearer Token |
| DELETE | /projects/{project_id} | Delete project | Bearer Token |
| POST | /tasks | Create task | Bearer Token |
| GET | /tasks | Get all tasks | Bearer Token |
| GET | /tasks/{task_id} | Get task by ID | Bearer Token |
| PUT | /tasks/{task_id} | Update task | Bearer Token |
| DELETE | /tasks/{task_id} | Delete task | Bearer Token |
| POST | /comments | Create comment | Bearer Token |
| GET | /comments | Get all comments | Bearer Token |
| GET | /comments/{comment_id} | Get comment by ID | Bearer Token |
| PUT | /comments/{comment_id} | Update comment | Bearer Token |
| DELETE | /comments/{comment_id} | Delete comment | Bearer Token |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | NOT NULL |
| email | VARCHAR(255) | NOT NULL |
| password | VARCHAR(255) | NOT NULL |

### Table: projects
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(255) | NOT NULL |
| description | TEXT |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

### Table: tasks
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(255) | NOT NULL |
| description | TEXT |
| due_date | DATE |
| priority | INTEGER |
| project_id | INTEGER | FK |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

### Table: comments
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| text | TEXT | NOT NULL |
| task_id | INTEGER | FK |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

## Security Considerations
- **Authentication**: The application will use OAuth2 Password Flow for authentication. Users will be required to provide a valid username and password to access the API.
- **Authorization**: The application will use JSON Web Tokens (JWT) to authenticate and authorize users. Users will be required to provide a valid JWT to access protected API endpoints.
- **Data Encryption**: The application will use SSL/TLS encryption to protect data in transit.
- **Input Validation**: The application will use FastAPI's built-in input validation to ensure that user input is valid and secure.

## Deployment Notes
- **Containerization**: The application will be containerized using Docker.
- **Orchestration**: The application will be deployed using Kubernetes.
- **Load Balancing**: The application will be load balanced using HAProxy.
- **Monitoring**: The application will be monitored using Prometheus and Grafana.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP. This decision was made to simplify the development process and reduce the complexity of the application.
- **ADR-002**: Use OAuth2 Password Flow for authentication. This decision was made to provide a secure and scalable authentication mechanism.
- **ADR-003**: Use Celery for task queueing. This decision was made to provide a scalable and fault-tolerant task queueing mechanism.