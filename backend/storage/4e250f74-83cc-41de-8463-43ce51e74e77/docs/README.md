# Hello World API

## Overview
The Hello World API project aims to design and implement a simple REST API with a single endpoint that returns a 'hello world' message.

## Features
* Single endpoint, `/hello`, that returns a 'hello world' message
* Responds to HTTP GET requests
* Returns a JSON response with a single key, `message`, containing the 'hello world' message

## Quick Start
To get started with the Hello World API, follow these steps:
1. Clone the repository: `git clone https://github.com/your-repo/hello-world-api.git`
2. Install dependencies: `pip install -r requirements.txt`
3. Run the API: `uvicorn main:app --host 0.0.0.0 --port 8000`

## Environment Variables
The following environment variables are used by the API:
| Variable | Description |
| --- | --- |
| `PORT` | The port number to listen on (default: 8000) |
| `HOST` | The host IP address to listen on (default: 0.0.0.0) |

## API Overview
The API has one endpoint, `/hello`, that returns a 'hello world' message.

## License
The Hello World API is licensed under the MIT License.