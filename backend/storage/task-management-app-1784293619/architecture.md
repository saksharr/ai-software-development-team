# Architecture: Task Management App

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| Authentication | OAuth2 Password | 3.0 |
| Email Service | SendGrid | 6.3 |
| API Client | Requests | 2.28 |
| Testing Framework | Pytest | 7.1 |
| Code Analysis | Black | 22.3 |
| Code Linter | Flake8 | 5.0 |
| Code Formatter | Autopep8 | 1.6 |

## System Components
- **API Layer**: This layer is responsible for handling incoming HTTP requests and returning responses. It will be implemented using FastAPI, a modern, fast (high-performance), web framework for building APIs with Python 3.7+ based on standard Python type hints.
- **Service Layer**: This layer will contain the business logic of the application. It will be responsible for interacting with the data layer, performing calculations, and making decisions. It will be implemented using Python classes and functions.
- **Data Layer**: This layer will be responsible for storing and retrieving data from the database. It will be implemented using SQLAlchemy, a SQL toolkit and Object-Relational Mapping (ORM) system for Python.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /users | Create user | No |
| POST | /login | Login user | No |
| GET | /tasks | Get all tasks | Yes |
| POST | /tasks | Create task | Yes |
| GET | /tasks/{task_id} | Get task by ID | Yes |
| PUT | /tasks/{task_id} | Update task | Yes |
| DELETE | /tasks/{task_id} | Delete task | Yes |
| GET | /teams | Get all teams | Yes |
| POST | /teams | Create team | Yes |
| GET | /teams/{team_id} | Get team by ID | Yes |
| PUT | /teams/{team_id} | Update team | Yes |
| DELETE | /teams/{team_id} | Delete team | Yes |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | UNIQUE |
| password | VARCHAR(255) | NOT NULL |
| email | VARCHAR(255) | UNIQUE |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

### Table: teams
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(255) | NOT NULL |
| description | TEXT | |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

### Table: tasks
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | NOT NULL |
| description | TEXT | |
| due_date | DATE | |
| priority | INTEGER | |
| team_id | INTEGER | FK |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

### Table: task_comments
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| task_id | INTEGER | FK |
| user_id | INTEGER | FK |
| comment | TEXT | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

### Table: task_files
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| task_id | INTEGER | FK |
| file_name | VARCHAR(255) | NOT NULL |
| file_path | VARCHAR(255) | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP |

## Security Considerations
- **Authentication**: The application will use OAuth2 Password for user authentication. This will ensure that only authorized users can access the application.
- **Authorization**: The application will use role-based access control to ensure that users can only access the features and data that they are authorized to.
- **Data Encryption**: The application will use encryption to protect sensitive data, such as user passwords and task descriptions.
- **Input Validation**: The application will use input validation to ensure that user input is valid and does not contain any malicious code.

## Deployment Notes
- **Environment**: The application will be deployed on a Linux-based environment with a Python 3.7+ runtime.
- **Database**: The application will use a SQLite database for development and testing, and a PostgreSQL database for production.
- **Server**: The application will be served by a WSGI server, such as Gunicorn.
- **Load Balancer**: The application will be load-balanced using a HAProxy server.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP
- **ADR-002**: Use OAuth2 Password for user authentication
- **ADR-003**: Use role-based access control for authorization
- **ADR-004**: Use encryption to protect sensitive data
- **ADR-005**: Use input validation to ensure user input is valid