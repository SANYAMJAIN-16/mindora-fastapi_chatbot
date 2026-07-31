# Mindora FastAPI Chatbot

Mindora FastAPI Chatbot is a backend service for building and serving an AI-powered chatbot with FastAPI. It is designed to handle chat requests, manage conversation flow, integrate with an LLM provider, and expose clean API endpoints that can be consumed by a frontend, mobile app, or third-party client.

## Features

* FastAPI-based REST API
* Chat endpoint for user conversation
* LLM integration for generating responses
* Structured request and response handling
* Support for conversation history and session-based chat flow
* Ready for local development and deployment
* Easy to connect with frontend applications

## Tech Stack

* **Backend:** FastAPI, Python
* **Server:** Uvicorn / ASGI
* **Database:** MongoDB or other supported storage layer
* **AI / LLM:** OpenAI / Anthropic / Groq / Gemini / other providers, depending on configuration
* **Deployment:** Render / Railway / Vercel / any Python hosting platform

## Project Structure

```bash
.
├── app/
├── routes/
├── models/
├── services/
├── utils/
├── main.py
├── requirements.txt
└── README.md
```

> The exact structure may vary depending on the repository.

## Getting Started

### Prerequisites

* Python 3.10+
* pip
* Git
* A valid LLM API key
* MongoDB connection string if the project uses a database

### Clone the Repository

```bash
git clone https://github.com/SANYAMJAIN-16/mindora-fastapi_chatbot.git
cd mindora-fastapi_chatbot
```

### Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it:

**Windows**

```bash
.venv\Scripts\activate
```

**macOS/Linux**

```bash
source .venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file in the project root and add the required variables:

```env
MONGO_URI=your_mongodb_connection_string
OPENAI_API_KEY=your_openai_api_key
ANTHROPIC_API_KEY=your_anthropic_api_key
GROQ_API_KEY=your_groq_api_key
GEMINI_API_KEY=your_gemini_api_key
SECRET_KEY=your_secret_key
```

Use only the keys that your project actually needs.

## Run the Application

Start the FastAPI server with:

```bash
uvicorn main:app --reload
```

If your entry file is different, replace `main:app` with the correct module path.

## API Endpoints

Typical endpoints in this project may include:

* `GET /` — Health check or welcome route
* `POST /chat` — Send a message to the chatbot
* `POST /conversation` — Create or continue a conversation
* `GET /history` — Fetch chat history
* `GET /docs` — Swagger UI
* `GET /redoc` — ReDoc documentation

## Example Request

```bash
curl -X POST "http://127.0.0.1:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello, how can you help me?"
  }'
```

## Example Response

```json
{
  "success": true,
  "reply": "Hello! I can help you with your questions."
}
```

## Deployment

You can deploy this project on platforms such as Render, Railway, or any environment that supports Python FastAPI applications.

### Example startup command

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

Make sure all environment variables are configured in the deployment dashboard.

## Troubleshooting

### Module not found

Check that the virtual environment is activated and dependencies are installed correctly.

### API key errors

Verify that the API key environment variable is set and valid.

### Database connection issues

Check the MongoDB URI, network access, and database permissions.

### CORS issues

If the frontend cannot reach the backend, make sure CORS middleware is configured properly.

## Contributing

Pull requests are welcome. For major changes, open an issue first to discuss what you would like to change.

## License

Add your preferred license here.

## Author

Maintained by **Sanyam Jain**.
