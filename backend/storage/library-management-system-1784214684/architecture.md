# Architecture: Library Management System

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| Authentication | OAuth2 Password Bearer | 3.5 |
| Authorization | JWT | 1.7 |
| Logging | Loguru | 0.6 |
| Testing | Pytest | 7.1 |
| CI/CD | GitHub Actions | 3.5 |

## System Components
- **API Layer**: This layer is responsible for handling incoming HTTP requests and returning responses. It will be implemented using FastAPI, which provides a high-level API for building web applications.
- **Service Layer**: This layer encapsulates business logic and provides a layer of abstraction between the API layer and the data layer. It will be implemented using Python classes and functions.
- **Data Layer**: This layer is responsible for interacting with the database. It will be implemented using SQLAlchemy, which provides a high-level interface for interacting with databases.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /items | Create item | No |
| GET | /items | Retrieve all items | No |
| GET | /items/{item_id} | Retrieve item by ID | No |
| PUT | /items/{item_id} | Update item | No |
| DELETE | /items/{item_id} | Delete item | No |
| POST | /users | Create user | No |
| GET | /users | Retrieve all users | No |
| GET | /users/{user_id} | Retrieve user by ID | No |
| PUT | /users/{user_id} | Update user | No |
| DELETE | /users/{user_id} | Delete user | No |
| POST | /borrowings | Create borrowing | No |
| GET | /borrowings | Retrieve all borrowings | No |
| GET | /borrowings/{borrowing_id} | Retrieve borrowing by ID | No |
| PUT | /borrowings/{borrowing_id} | Update borrowing | No |
| DELETE | /borrowings/{borrowing_id} | Delete borrowing | No |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | NOT NULL |
| password | VARCHAR(255) | NOT NULL |
| email | VARCHAR(255) | NOT NULL |
| role | VARCHAR(255) | NOT NULL |

### Table: items
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | NOT NULL |
| author | VARCHAR(255) | NOT NULL |
| isbn | VARCHAR(255) | NOT NULL |
| status | VARCHAR(255) | NOT NULL |

### Table: borrowings
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| user_id | INTEGER | FK, NOT NULL |
| item_id | INTEGER | FK, NOT NULL |
| borrowing_date | DATE | NOT NULL |
| return_date | DATE | NOT NULL |

## Security Considerations
- **Authentication**: The system will use OAuth2 Password Bearer for authentication, which will allow users to authenticate using their username and password.
- **Authorization**: The system will use JWT for authorization, which will allow users to access protected routes based on their role.
- **Data Encryption**: The system will use encryption to protect sensitive data, such as user passwords and borrowing information.
- **Input Validation**: The system will use input validation to prevent SQL injection and cross-site scripting (XSS) attacks.

## Deployment Notes
- **Containerization**: The system will be containerized using Docker to ensure consistency and reproducibility across different environments.
- **Orchestration**: The system will be orchestrated using Kubernetes to manage the deployment and scaling of the application.
- **Monitoring**: The system will be monitored using Prometheus and Grafana to track performance and errors.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP
  - **Rationale**: SQLite is a lightweight database that is easy to set up and maintain, making it a good choice for a proof-of-concept or minimum viable product (MVP).
  - **Decision**: Use SQLite as the database for the MVP.

- **ADR-002**: Use FastAPI as the web framework
  - **Rationale**: FastAPI is a modern web framework that provides a high-level API for building web applications, making it a good choice for a fast and scalable application.
  - **Decision**: Use FastAPI as the web framework for the application.

- **ADR-003**: Use OAuth2 Password Bearer for authentication
  - **Rationale**: OAuth2 Password Bearer is a widely used authentication protocol that provides a secure way to authenticate users, making it a good choice for the application.
  - **Decision**: Use OAuth2 Password Bearer for authentication.