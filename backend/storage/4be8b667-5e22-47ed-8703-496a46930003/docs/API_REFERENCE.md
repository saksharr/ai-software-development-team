# API Reference

## Endpoints
### User Endpoints
* **POST /users**: Creates a new user
* **GET /users**: Retrieves a list of all users
* **GET /users/{user_id}**: Retrieves a user by ID
* **PUT /users/{user_id}**: Updates a user
* **DELETE /users/{user_id}**: Deletes a user

### Article Endpoints
* **POST /articles**: Creates a new article
* **GET /articles**: Retrieves a list of all articles
* **GET /articles/{article_id}**: Retrieves an article by ID
* **PUT /articles/{article_id}**: Updates an article
* **DELETE /articles/{article_id}**: Deletes an article

### Category Endpoints
* **POST /categories**: Creates a new category
* **GET /categories**: Retrieves a list of all categories
* **GET /categories/{category_id}**: Retrieves a category by ID
* **PUT /categories/{category_id}**: Updates a category
* **DELETE /categories/{category_id}**: Deletes a category

### Tag Endpoints
* **POST /tags**: Creates a new tag
* **GET /tags**: Retrieves a list of all tags
* **GET /tags/{tag_id}**: Retrieves a tag by ID
* **PUT /tags/{tag_id}**: Updates a tag
* **DELETE /tags/{tag_id}**: Deletes a tag

### Comment Endpoints
* **POST /comments**: Creates a new comment
* **GET /comments**: Retrieves a list of all comments
* **GET /comments/{comment_id}**: Retrieves a comment by ID
* **PUT /comments/{comment_id}**: Updates a comment
* **DELETE /comments/{comment_id}**: Deletes a comment

### Like Endpoints
* **POST /likes**: Creates a new like
* **GET /likes**: Retrieves a list of all likes
* **GET /likes/{like_id}**: Retrieves a like by ID
* **PUT /likes/{like_id}**: Updates a like
* **DELETE /likes/{like_id}**: Deletes a like

### Search Endpoints
* **GET /search**: Searches for articles by title, category, or tag