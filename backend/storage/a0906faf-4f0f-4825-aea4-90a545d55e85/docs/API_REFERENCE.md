# API Reference

## Endpoints
### Book Endpoints
* **GET /books**: Returns a list of all books in the catalog.
* **GET /books/{book_id}**: Returns a specific book by ID.
* **POST /books**: Creates a new book record.
* **PUT /books/{book_id}**: Updates a book record.
* **DELETE /books/{book_id}**: Deletes a book record.

### Member Endpoints
* **GET /members**: Returns a list of all members.
* **GET /members/{member_id}**: Returns a specific member by ID.
* **POST /members**: Creates a new member record.
* **PUT /members/{member_id}**: Updates a member record.
* **DELETE /members/{member_id}**: Deletes a member record.

### Borrowing Endpoints
* **POST /borrow**: Creates a new borrowing record.
* **GET /borrow/{borrow_id}**: Returns a specific borrowing record by ID.
* **PUT /borrow/{borrow_id}**: Updates a borrowing record.
* **DELETE /borrow/{borrow_id}**: Deletes a borrowing record.