# Blog Platform

## Overview
The blog platform is designed to provide a user-friendly interface for users to register, create articles, categorize and tag them, and engage with other users through comments and likes.

## Features
* User registration
* Article creation
* Category management
* Tag management
* Comment management
* Like management
* Search functionality

## Quick Start
1. Clone the repository: `git clone https://github.com/username/repository.git`
2. Install dependencies: `pip install -r requirements.txt`
3. Run the application: `uvicorn main:app --host 0.0.0.0 --port 8000`

## Environment Variables
| Variable | Description |
| --- | --- |
| `DATABASE_URL` | Database connection URL |
| `JWT_SECRET_KEY` | JWT secret key |
| `API_TITLE` | API title |
| `API_VERSION` | API version |

## API Overview
The API has the following endpoints:
* **POST /users**: Creates a new user
* **GET /users**: Retrieves a list of all users
* **GET /users/{user_id}**: Retrieves a user by ID
* **PUT /users/{user_id}**: Updates a user
* **DELETE /users/{user_id}**: Deletes a user
* **POST /articles**: Creates a new article
* **GET /articles**: Retrieves a list of all articles
* **GET /articles/{article_id}**: Retrieves an article by ID
* **PUT /articles/{article_id}**: Updates an article
* **DELETE /articles/{article_id}**: Deletes an article

## License
The blog platform is licensed under the MIT License.