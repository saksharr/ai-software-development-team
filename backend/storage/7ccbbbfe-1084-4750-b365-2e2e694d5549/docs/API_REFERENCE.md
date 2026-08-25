# API Reference

## Endpoints
### Book Endpoints
* **GET /books**: Returns a list of all book records.
* **POST /books**: Creates a new book record.
* **GET /books/{book_id}**: Returns a specific book record by ID.
* **PUT /books/{book_id}**: Updates a specific book record by ID.
* **DELETE /books/{book_id}**: Deletes a specific book record by ID.

### Member Endpoints
* **GET /members**: Returns a list of all member records.
* **POST /members**: Creates a new member record.
* **GET /members/{member_id}**: Returns a specific member record by ID.
* **PUT /members/{member_id}**: Updates a specific member record by ID.
* **DELETE /members/{member_id}**: Deletes a specific member record by ID.

### Borrowing Endpoints
* **POST /borrow**: Creates a new borrowing record.
* **POST /return**: Creates a new return record.

### Search Endpoint
* **GET /search**: Returns a list of book records matching the search query.