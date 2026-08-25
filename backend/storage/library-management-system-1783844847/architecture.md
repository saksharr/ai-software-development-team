# Architecture: Library Management System

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Authentication | PyJWT | 2.4 |
| Security | cryptography | 3.4 |
| Testing | Pytest | 7.1 |
| Logging | Loguru | 0.8 |

## System Components
- **API Layer**: This layer is responsible for handling incoming HTTP requests, validating user input, and returning responses. It will be implemented using FastAPI.
- **Service Layer**: This layer encapsulates business logic and provides a layer of abstraction between the API layer and the data layer. It will be implemented using Python classes.
- **Data Layer**: This layer is responsible for interacting with the database and performing CRUD operations. It will be implemented using SQLAlchemy.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /users/register | Create a new user account | No |
| POST | /users/login | Login an existing user | No |
| GET | /items | Retrieve a list of all items | Yes |
| POST | /items | Create a new item | Yes |
| GET | /items/{item_id} | Retrieve a specific item by ID | Yes |
| PUT | /items/{item_id} | Update a specific item by ID | Yes |
| DELETE | /items/{item_id} | Delete a specific item by ID | Yes |
| GET | /users/me | Retrieve the currently logged-in user's information | Yes |
| GET | /admin/dashboard | Retrieve the admin dashboard | Yes |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | UNIQUE |
| password | VARCHAR(255) | |
| role | VARCHAR(255) | |

### Table: items
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | |
| author | VARCHAR(255) | |
| publication_date | DATE | |
| status | VARCHAR(255) | |

## Security Considerations
- **User Authentication**: The system will use PyJWT to authenticate users and verify their tokens.
- **Password Hashing**: The system will use the `cryptography` library to hash and verify passwords securely.
- **Data Encryption**: The system will use the `cryptography` library to encrypt sensitive data, such as passwords and credit card numbers.
- **Input Validation**: The system will use FastAPI's built-in validation features to ensure that user input is valid and secure.
- **CSRF Protection**: The system will use FastAPI's built-in CSRF protection features to prevent cross-site request forgery attacks.

## Deployment Notes
- The system will be deployed on a Linux-based server with a minimum of 2 GB of RAM and 1 CPU core.
- The system will use a WSGI server, such as Gunicorn, to serve the application.
- The system will use a reverse proxy server, such as NGINX, to handle incoming HTTP requests and route them to the WSGI server.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP. This decision was made to keep the system simple and easy to implement, while still providing a robust and scalable architecture.
- **ADR-002**: Use FastAPI for the API layer. This decision was made to take advantage of FastAPI's high-performance and scalability features, as well as its built-in support for asynchronous programming.
- **ADR-003**: Use SQLAlchemy for the data layer. This decision was made to take advantage of SQLAlchemy's high-level abstractions and its built-in support for database migrations and schema evolution.