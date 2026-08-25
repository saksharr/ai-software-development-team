# Architecture: Library Management System

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| Authentication | OAuth2 Password | 0.15.0 |
| Authorization | Role-Based Access Control | - |
| Testing Framework | Pytest | 7.1.2 |
| Logging Framework | Loguru | 0.8.0 |

## System Components
- **API Layer**: This layer is responsible for handling incoming HTTP requests and returning responses. It will be implemented using FastAPI, a modern, fast (high-performance), web framework for building APIs with Python 3.7+ based on standard Python type hints.
- **Service Layer**: This layer encapsulates the business logic of the application. It will be responsible for performing complex operations, such as validating user input, processing payments, and sending notifications. The service layer will be implemented using Python classes and functions.
- **Data Layer**: This layer is responsible for interacting with the database. It will be implemented using SQLAlchemy, a popular ORM (Object-Relational Mapping) tool for Python.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /items | Create item | No |
| GET | /items | Retrieve all items | No |
| GET | /items/{item_id} | Retrieve item by ID | No |
| PUT | /items/{item_id} | Update item | Yes |
| DELETE | /items/{item_id} | Delete item | Yes |
| POST | /users | Create user | No |
| GET | /users | Retrieve all users | No |
| GET | /users/{user_id} | Retrieve user by ID | No |
| PUT | /users/{user_id} | Update user | Yes |
| DELETE | /users/{user_id} | Delete user | Yes |
| POST | /borrowings | Create borrowing | Yes |
| GET | /borrowings | Retrieve all borrowings | Yes |
| GET | /borrowings/{borrowing_id} | Retrieve borrowing by ID | Yes |
| PUT | /borrowings/{borrowing_id} | Update borrowing | Yes |
| DELETE | /borrowings/{borrowing_id} | Delete borrowing | Yes |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | NOT NULL |
| email | VARCHAR(255) | NOT NULL |
| password | VARCHAR(255) | NOT NULL |
| role | VARCHAR(255) | NOT NULL |

### Table: items
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | NOT NULL |
| author | VARCHAR(255) | NOT NULL |
| publication_date | DATE | NOT NULL |
| status | VARCHAR(255) | NOT NULL |

### Table: borrowings
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| user_id | INTEGER | FK |
| item_id | INTEGER | FK |
| borrowing_date | DATE | NOT NULL |
| return_date | DATE | NOT NULL |
| status | VARCHAR(255) | NOT NULL |

## Security Considerations
- **Authentication**: The application will use OAuth2 Password for authentication. Users will be required to provide a username and password to access the API.
- **Authorization**: The application will use Role-Based Access Control (RBAC) for authorization. Users will be assigned roles, and each role will have specific permissions.
- **Data Encryption**: The application will use SSL/TLS encryption to secure data in transit.
- **Input Validation**: The application will use input validation to prevent SQL injection and cross-site scripting (XSS) attacks.

## Deployment Notes
- **Containerization**: The application will be containerized using Docker.
- **Orchestration**: The application will be orchestrated using Kubernetes.
- **Cloud Provider**: The application will be deployed on Amazon Web Services (AWS).

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP. This decision was made to simplify the development process and reduce the complexity of the application.
- **ADR-002**: Use FastAPI as the web framework. This decision was made due to FastAPI's high-performance capabilities and ease of use.
- **ADR-003**: Use SQLAlchemy as the ORM. This decision was made due to SQLAlchemy's popularity and ease of use.