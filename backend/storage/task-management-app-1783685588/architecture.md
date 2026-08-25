# Architecture: Task Management App

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| Authentication | OAuth2 Password | 3.1.0 |
| Authorization | JWT | 2.3.0 |
| Email Service | Mailgun | 3.3.0 |
| Logging | Loguru | 0.8.1 |
| Testing Framework | Pytest | 7.1.2 |
| Code Analysis | Black | 22.6.0 |
| Type Hinting | Pydantic | 1.9.1 |

## System Components
- **API Layer**: Responsible for handling incoming HTTP requests, validating input data, and returning responses to the client.
- **Service Layer**: Acts as an intermediary between the API Layer and the Data Layer, encapsulating business logic and providing a layer of abstraction.
- **Data Layer**: Handles data storage and retrieval, using the SQLAlchemy ORM to interact with the SQLite database.
- **Repository**: Responsible for encapsulating data access and providing a layer of abstraction between the Service Layer and the Data Layer.
- **Database**: Stores application data, using a SQLite database for simplicity in the MVP.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /projects | Create new project | No |
| GET | /projects | Retrieve list of projects | Yes |
| GET | /projects/{project_id} | Retrieve project details | Yes |
| PUT | /projects/{project_id} | Update project details | Yes |
| DELETE | /projects/{project_id} | Delete project | Yes |
| POST | /tasks | Create new task | No |
| GET | /tasks | Retrieve list of tasks | Yes |
| GET | /tasks/{task_id} | Retrieve task details | Yes |
| PUT | /tasks/{task_id} | Update task details | Yes |
| DELETE | /tasks/{task_id} | Delete task | Yes |
| POST | /users | Create new user | No |
| GET | /users | Retrieve list of users | Yes |
| GET | /users/{user_id} | Retrieve user details | Yes |
| PUT | /users/{user_id} | Update user details | Yes |
| DELETE | /users/{user_id} | Delete user | Yes |

## Database Schema
### Table: projects
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(255) | NOT NULL |
| description | TEXT | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

### Table: tasks
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| project_id | INTEGER | FK |
| title | VARCHAR(255) | NOT NULL |
| description | TEXT | NOT NULL |
| due_date | DATE | NOT NULL |
| priority | INTEGER | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | NOT NULL |
| email | VARCHAR(255) | NOT NULL |
| password | VARCHAR(255) | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

### Table: task_assignments
| Column | Type | Constraints |
|--------|------|-------------|
| task_id | INTEGER | FK |
| user_id | INTEGER | FK |
| assigned_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |

### Table: comments
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| task_id | INTEGER | FK |
| user_id | INTEGER | FK |
| comment | TEXT | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |

### Table: file_attachments
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| task_id | INTEGER | FK |
| file_name | VARCHAR(255) | NOT NULL |
| file_path | VARCHAR(255) | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |

## Security Considerations
- **Authentication**: The application uses OAuth2 Password for authentication, with a username and password combination.
- **Authorization**: The application uses JWT for authorization, with a JSON Web Token issued upon successful authentication.
- **Data Encryption**: The application uses SSL/TLS encryption for data in transit.
- **Input Validation**: The application uses Pydantic for input validation, ensuring that user input is valid and consistent.
- **Error Handling**: The application uses Loguru for error handling, logging errors and exceptions to a file.

## Deployment Notes
- **Environment**: The application is deployed on a Linux-based environment, using a WSGI server such as Gunicorn.
- **Database**: The application uses a SQLite database for simplicity in the MVP, but can be easily migrated to a more robust database such as PostgreSQL.
- **Scaling**: The application is designed to scale horizontally, with multiple instances of the application running behind a load balancer.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP.
- **ADR-002**: Use OAuth2 Password for authentication.
- **ADR-003**: Use JWT for authorization.
- **ADR-004**: Use Pydantic for input validation.
- **ADR-005**: Use Loguru for error handling.
- **ADR-006**: Use Gunicorn as the WSGI server.
- **ADR-007**: Use a load balancer for horizontal scaling.