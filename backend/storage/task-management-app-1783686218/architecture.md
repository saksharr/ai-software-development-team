# Architecture: Task Management App

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| Asynchronous Library | asyncio | 3.9 |
| Authentication Library | PyJWT | 2.4 |
| Email Library | python-sender | 1.1 |
| Testing Framework | Pytest | 7.1 |
| Code Analysis Tool | mypy | 1.0 |
| Code Style Checker | black | 22.6 |
| Code Formatter | autopep8 | 1.5 |

## System Components
- **API Layer**: Responsible for handling incoming HTTP requests and returning responses. This layer will be implemented using FastAPI.
- **Service Layer**: Responsible for encapsulating business logic and providing a layer of abstraction between the API layer and the data layer. This layer will be implemented using Python classes.
- **Data Layer**: Responsible for interacting with the database and performing CRUD operations. This layer will be implemented using SQLAlchemy.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /users | Create user | No |
| POST | /projects | Create project | Yes |
| POST | /tasks | Create task | Yes |
| POST | /subtasks | Create subtask | Yes |
| GET | /projects/{project_id} | Get project details | Yes |
| GET | /tasks/{task_id} | Get task details | Yes |
| GET | /subtasks/{subtask_id} | Get subtask details | Yes |
| PUT | /projects/{project_id} | Update project details | Yes |
| PUT | /tasks/{task_id} | Update task details | Yes |
| PUT | /subtasks/{subtask_id} | Update subtask details | Yes |
| DELETE | /projects/{project_id} | Delete project | Yes |
| DELETE | /tasks/{task_id} | Delete task | Yes |
| DELETE | /subtasks/{subtask_id} | Delete subtask | Yes |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | UNIQUE |
| email | VARCHAR(255) | UNIQUE |
| password | VARCHAR(255) | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

### Table: projects
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(255) | NOT NULL |
| description | TEXT | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |
| user_id | INTEGER | FK, references users(id) |

### Table: tasks
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(255) | NOT NULL |
| description | TEXT | NOT NULL |
| due_date | DATE | NOT NULL |
| priority | INTEGER | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |
| project_id | INTEGER | FK, references projects(id) |

### Table: subtasks
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(255) | NOT NULL |
| description | TEXT | NOT NULL |
| due_date | DATE | NOT NULL |
| priority | INTEGER | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |
| task_id | INTEGER | FK, references tasks(id) |

## Security Considerations
- **Authentication**: The application will use JSON Web Tokens (JWT) for authentication. Users will be required to provide a valid JWT token to access protected routes.
- **Authorization**: The application will use role-based access control to determine which users have access to which resources.
- **Data Encryption**: The application will use encryption to protect sensitive data, such as passwords and file attachments.
- **Input Validation**: The application will use input validation to prevent SQL injection and cross-site scripting (XSS) attacks.

## Deployment Notes
- **Containerization**: The application will be containerized using Docker to ensure consistency and portability across different environments.
- **Orchestration**: The application will be deployed using Kubernetes to manage and scale the application in a cloud-native environment.
- **Monitoring**: The application will be monitored using Prometheus and Grafana to track performance and identify issues.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP. This decision was made to keep the initial implementation simple and focused on the core features of the application.
- **ADR-002**: Use FastAPI as the web framework. This decision was made due to FastAPI's high performance, ease of use, and support for asynchronous programming.
- **ADR-003**: Use SQLAlchemy as the ORM. This decision was made due to SQLAlchemy's maturity, flexibility, and support for various databases.