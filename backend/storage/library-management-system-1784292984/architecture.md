# Architecture: Library Management System

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| Authentication | OAuth2 Password | 3.0 |
| Authorization | Role-Based Access Control |  |
| Testing Framework | Pytest | 7.1 |
| Logging | Loguru | 0.8 |
| API Documentation | Swagger UI |  |

## System Components
- **API Layer**: Responsible for handling incoming HTTP requests, validating input data, and returning responses in a standardized format.
- **Service Layer**: Provides business logic for the application, encapsulating complex operations and interactions with the data layer.
- **Data Layer**: Manages data storage and retrieval using the SQLite database with SQLAlchemy as the ORM.
- **Repository Layer**: Acts as an abstraction layer between the service layer and the data layer, providing data access and manipulation.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /items | Create item (book) | No |
| GET | /items | Retrieve all items (books) | No |
| GET | /items/{item_id} | Retrieve item (book) by ID | No |
| PUT | /items/{item_id} | Update item (book) | Auth |
| DELETE | /items/{item_id} | Delete item (book) | Auth |
| POST | /users | Create user | No |
| GET | /users | Retrieve all users | No |
| GET | /users/{user_id} | Retrieve user by ID | No |
| PUT | /users/{user_id} | Update user | Auth |
| DELETE | /users/{user_id} | Delete user | Auth |
| POST | /borrowings | Create borrowing record | Auth |
| GET | /borrowings | Retrieve all borrowing records | Auth |
| GET | /borrowings/{borrowing_id} | Retrieve borrowing record by ID | Auth |
| PUT | /borrowings/{borrowing_id} | Update borrowing record | Auth |
| DELETE | /borrowings/{borrowing_id} | Delete borrowing record | Auth |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | UNIQUE |
| password | VARCHAR(255) | NOT NULL |
| role | VARCHAR(255) | NOT NULL |

### Table: items
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | NOT NULL |
| author | VARCHAR(255) | NOT NULL |
| publication_date | DATE | NOT NULL |
| isbn | VARCHAR(255) | UNIQUE |

### Table: borrowings
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| user_id | INTEGER | FK, NOT NULL |
| item_id | INTEGER | FK, NOT NULL |
| borrowing_date | DATE | NOT NULL |
| return_date | DATE | NOT NULL |

## Security Considerations
- **Authentication**: OAuth2 Password will be used for user authentication, ensuring secure password storage and verification.
- **Authorization**: Role-Based Access Control will be implemented to restrict access to sensitive data and operations based on user roles.
- **Data Encryption**: Data will be encrypted at rest using SQLite's built-in encryption features.
- **Input Validation**: Input data will be validated and sanitized to prevent SQL injection and cross-site scripting (XSS) attacks.

## Deployment Notes
- **Containerization**: The application will be containerized using Docker to ensure consistent and reproducible deployments.
- **Orchestration**: Kubernetes will be used for orchestration and management of the containerized application.
- **Monitoring**: Prometheus and Grafana will be used for monitoring and logging of the application.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP.
- **ADR-002**: Implement OAuth2 Password for user authentication.
- **ADR-003**: Use Role-Based Access Control for authorization.
- **ADR-004**: Containerize the application using Docker.
- **ADR-005**: Use Kubernetes for orchestration and management.