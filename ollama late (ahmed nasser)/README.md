# Routing and Chaining with LangChain and Ollama

## Project Overview

This project demonstrates how to build an AI assistant that classifies user requests and routes them to specialized handlers using LangChain and a locally running Ollama model.

The application supports three categories:

- **Travel:** Travel planning and itinerary generation.
- **Support:** Technical support and troubleshooting.
- **Other:** General questions that do not belong to the previous categories.

## Architecture

The application follows this workflow:

1. Receive the user's request.
2. Use an LLM-based routing chain to classify the request.
3. Use RunnableBranch to select the appropriate handler.
4. Execute the selected handler.
5. Return the response through a Streamlit chat interface.

## Handlers

### Travel Handler
Uses a two-step chain:
1. Extract travel details such as destination, duration, and interests.
2. Generate a day-by-day travel itinerary.

### Support Handler
Uses a two-step chain:
1. Analyze the user's technical support problem.
2. Generate relevant troubleshooting instructions.

### Other Handler
Uses a single-step chain to answer general questions.

## Technologies

- Python 3.12
- LangChain
- LangChain Core
- LangChain Ollama
- Ollama
- Qwen 2.5 (3B)
- Streamlit

## Project Structure

```text
Routing_Chaining_LangChain_Ollama/
│
├── handlers/
│   ├── travel_handler.py
│   ├── support_handler.py
│   └── other_handler.py
│
├── tests/
│
├── app.py
├── main.py
├── config.py
├── llm.py
├── routing.py
├── requirements.txt
├── README.md
├── LEARNING_NOTES.md
└── .gitignore


