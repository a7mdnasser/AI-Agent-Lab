# Introduction to AI Agents

An AI agent is a system that uses a large language model to decide what actions to take,
often by calling tools, retrieving information, and reflecting on its own output.

## Retrieval-Augmented Generation (RAG)

RAG grounds model answers in external documents. Documents are split into chunks, each chunk is
converted to an embedding vector, and vectors are stored in a vector database such as ChromaDB.
At query time the question is embedded, the most similar chunks are retrieved, and they are passed
to the model as context.

## Agentic Design Patterns

- **Tool calling**: the model emits structured calls to functions such as a calculator.
- **Routing**: a classifier chooses which branch should handle the request.
- **Reflection**: the model critiques its draft answer and revises it if it is not grounded.
- **Planning**: the model decomposes a task into several steps.

## Context Engineering

Context engineering is the practice of structuring system prompts, retrieved context, and
conversation history so that the model receives exactly the information it needs.
