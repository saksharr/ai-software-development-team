# Architecture: School Management System

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| API Client | requests | 2.28 |
| Authentication | OAuth2 Password Flow |  |
| Security | PyJWT | 2.4 |
| Logging | Loguru | 0.7 |
| Testing | Pytest | 7.1 |
| Code Analysis | Black | 22.8 |
| Code Style | Pylint | 2.15 |
| Documentation | Sphinx | 5.0 |

## System Components
- **API Layer**: This layer is responsible for handling incoming HTTP requests and returning responses. It will be implemented using FastAPI.
- **Service Layer**: This layer encapsulates the business logic of the application. It will be implemented using Python classes and methods.
- **Data Layer**: This layer is responsible for interacting with the database. It will be implemented using SQLAlchemy.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /students | Create student | No |
| GET | /students | Get all students | No |
| GET | /students/{student_id} | Get student by ID | No |
| PUT | /students/{student_id} | Update student | No |
| DELETE | /students/{student_id} | Delete student | No |
| POST | /teachers | Create teacher | No |
| GET | /teachers | Get all teachers | No |
| GET | /teachers/{teacher_id} | Get teacher by ID | No |
| PUT | /teachers/{teacher_id} | Update teacher | No |
| DELETE | /teachers/{teacher_id} | Delete teacher | No |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | NOT NULL |
| password | VARCHAR(255) | NOT NULL |
| email | VARCHAR(255) | NOT NULL |

### Table: students
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(255) | NOT NULL |
| class | VARCHAR(255) | NOT NULL |
| section | VARCHAR(255) | NOT NULL |
| roll_number | VARCHAR(255) | NOT NULL |
| contact | VARCHAR(255) | NOT NULL |
| user_id | INTEGER | FK, NOT NULL |

### Table: teachers
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(255) | NOT NULL |
| subject | VARCHAR(255) | NOT NULL |
| contact | VARCHAR(255) | NOT NULL |
| user_id | INTEGER | FK, NOT NULL |

## Security Considerations
- **Authentication**: The application will use OAuth2 Password Flow for authentication.
- **Authorization**: The application will use role-based access control to authorize users.
- **Data Encryption**: The application will use PyJWT to encrypt sensitive data.
- **Input Validation**: The application will use Pytest to validate user input.

## Deployment Notes
- **Containerization**: The application will be containerized using Docker.
- **Orchestration**: The application will be orchestrated using Kubernetes.
- **Cloud Provider**: The application will be hosted on Google Cloud Platform.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP.
- **ADR-002**: Use FastAPI as the web framework due to its high performance and ease of use.
- **ADR-003**: Use SQLAlchemy as the ORM due to its high performance and ease of use.
- **ADR-004**: Use OAuth2 Password Flow for authentication due to its simplicity and security.