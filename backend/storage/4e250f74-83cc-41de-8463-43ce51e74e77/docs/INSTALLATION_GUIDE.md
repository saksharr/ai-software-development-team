# Installation Guide

## Prerequisites
* Python 3.8 or later
* pip 20.0 or later
* Docker (optional)

## Setup
To install the dependencies, run the following command:
```bash
pip install -r requirements.txt
```

## Running the API
To run the API, use the following command:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

## Docker Deployment
To deploy the API using Docker, follow these steps:
1. Build the Docker image: `docker build -t hello-world-api .`
2. Run the Docker container: `docker run -p 8000:8000 hello-world-api`