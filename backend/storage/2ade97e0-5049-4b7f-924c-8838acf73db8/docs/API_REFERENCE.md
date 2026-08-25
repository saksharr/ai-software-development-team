# API Reference

## Endpoints
### Book Endpoints
* **GET /books**: Returns a list of all books in the catalog.
* **POST /books**: Creates a new book record.
* **GET /books/{book_id}**: Returns a specific book record.
* **PUT /books/{book_id}**: Updates a book record.
* **DELETE /books/{book_id}**: Deletes a book record.

### Member Endpoints
* **GET /members**: Returns a list of all members.
* **POST /members**: Creates a new member record.
* **GET /members/{member_id}**: Returns a specific member record.
* **PUT /members/{member_id}**: Updates a member record.
* **DELETE /members/{member_id}**: Deletes a member record.

### Borrowing/Return Endpoints
* **POST /borrow**: Creates a new borrowing transaction.
* **POST /return**: Creates a new return transaction.

### Fine Endpoints
* **GET /fines**: Returns a list of all fines for a member.

### Search Endpoints
* **GET /search**: Searches for books by title, author, or keyword.