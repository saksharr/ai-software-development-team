# Hello API

## Overview
The Hello API project aims to design and implement a simple REST API using FastAPI. The primary goal is to create a single endpoint, GET /hello, that returns a 'hello world' message.

## Features
* Single endpoint: GET /hello
* Returns a 'hello world' message
* Built using FastAPI
* Supports HTTP protocol

## Quick Start
To get started with the Hello API, follow these steps:
1. Clone the repository: `git clone https://github.com/your-username/hello-api.git`
2. Install the dependencies: `pip install -r requirements.txt`
3. Run the API: `uvicorn main:app --host 0.0.0.0 --port 8000`

## Environment Variables
The following environment variables are used in the Hello API:
| Variable | Description |
| --- | --- |
| `PORT` | The port number to use for the API |
| `HOST` | The host IP address to use for the API |

## API Overview
The Hello API has a single endpoint:
* **GET /hello**: Returns a 'hello world' message.

## License
The Hello API is licensed under the MIT License.