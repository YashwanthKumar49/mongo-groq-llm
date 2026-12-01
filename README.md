# MongoDB + Groq AI Integration

A Python application that connects MongoDB with Groq LLM to retrieve trainee information and answer natural-language questions using database records.

## Project Overview

This project demonstrates how to integrate a NoSQL database with a Large Language Model (LLM).

The application retrieves trainee records from MongoDB, converts the records into JSON, and sends the data along with the user's question to Groq AI.

## Technology Stack

- Python
- MongoDB
- PyMongo
- Groq API
- Groq LLM (`openai/gpt-oss-120b`)
- python-dotenv

## Project Structure

```text
mongo-groq-llm/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── .env
```

## Features

- Connects Python to MongoDB.
- Retrieves trainee records from a MongoDB collection.
- Inserts and queries trainee information.
- Integrates Groq LLM through its API.
- Converts MongoDB documents into JSON.
- Accepts natural-language questions from the terminal.
- Generates answers using MongoDB records as context.

## Prerequisites

- Python 3
- MongoDB Server
- A Groq API key

## Installation

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd mongo-groq-llm
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment Configuration

Create a `.env` file in the project directory:

```env
GROQ_API_KEY=your_groq_api_key
```

Never commit your `.env` file or expose your API key.

## MongoDB Configuration

Start your MongoDB service:

```bash
sudo systemctl start mongod
```

The application expects MongoDB at:

```text
mongodb://localhost:27017/
```

Database: `training_center`

Collection: `trainees`

## Run the Application

```bash
python app.py
```

Enter a question when prompted.

Example questions:

- Show me Kavya's trainee information.
- Who is the oldest trainee?
- Show me all Python trainees.
- How many trainees are enrolled in AWS?

## Learning Objectives

- Python database connectivity
- MongoDB CRUD operations
- Environment variable management
- LLM API integration
- JSON serialization
- Natural-language querying with LLMs

## Future Improvements

- Build a continuous conversational chatbot.
- Implement proper RAG architecture.
- Add FastAPI endpoints.
- Add automated testing.
- Implement Docker-based deployment.
- Build a CI/CD pipeline using GitHub Actions.