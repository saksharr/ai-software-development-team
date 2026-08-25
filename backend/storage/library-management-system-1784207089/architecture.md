# Architecture: Library Management System

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| Authentication | OAuth2 Password | 3.0 |
| Authorization | Role-Based Access Control | - |
| Testing Framework | Pytest | 7.1 |
| Code Analysis | Pylint | 2.15 |
| Documentation | Sphinx | 5.3 |

## System Components
- **API Layer**: This layer is responsible for handling incoming HTTP requests and returning responses. It will be implemented using FastAPI, which provides a robust and high-performance framework for building APIs.
- **Service Layer**: This layer encapsulates the business logic of the application, interacting with the data layer to perform operations such as book cataloguing and member management. It will be implemented using Python classes and methods.
- **Data Layer**: This layer is responsible for storing and retrieving data from the database. It will be implemented using SQLAlchemy, which provides a high-level interface for interacting with the database.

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

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | UNIQUE |
| password | VARCHAR(255) | NOT NULL |
| role | VARCHAR(255) | NOT NULL |

### Table: books
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | NOT NULL |
| author | VARCHAR(255) | NOT NULL |
| publication_date | DATE | NOT NULL |
| genre | VARCHAR(255) | NOT NULL |
| availability | BOOLEAN | NOT NULL |

### Table: members
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | UNIQUE |
| password | VARCHAR(255) | NOT NULL |
| role | VARCHAR(255) | NOT NULL |
| borrowed_books | INTEGER | NOT NULL |

## Security Considerations
- **Authentication**: The system will use OAuth2 Password for authentication, which provides a secure and standardized way to authenticate users.
- **Authorization**: The system will use Role-Based Access Control (RBAC) to authorize users based on their roles.
- **Data Encryption**: The system will use encryption to protect sensitive data, such as passwords and credit card numbers.
- **Input Validation**: The system will validate all user input to prevent SQL injection and cross-site scripting (XSS) attacks.

## Deployment Notes
- **Server**: The system will be deployed on a Linux-based server with a minimum of 2 GB RAM and 2 CPU cores.
- **Database**: The system will use a SQLite database, which is a self-contained, file-based database that does not require a separate server process.
- **Web Server**: The system will use a WSGI server, such as Gunicorn, to serve the FastAPI application.
- **Load Balancing**: The system will use a load balancer to distribute incoming traffic across multiple instances of the application.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP. This decision was made to keep the system simple and easy to deploy, while still providing a robust and scalable database solution.
- **ADR-002**: Use FastAPI for building the API layer. This decision was made to take advantage of FastAPI's high-performance and robust features, such as automatic API documentation and support for asynchronous programming.
- **ADR-003**: Use OAuth2 Password for authentication. This decision was made to provide a secure and standardized way to authenticate users, while also providing a flexible and customizable authentication solution.