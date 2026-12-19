# Learning Notes: Routing and Chaining with LangChain

## 1. What is an LLM?

A Large Language Model (LLM) is an AI model trained on large amounts of text to understand and generate human language.

In this project, Qwen 2.5 3B classifies user requests and generates responses.

## 2. What is Ollama?

Ollama allows us to run language models locally on our computer.

We use Ollama to run Qwen 2.5 3B without depending on a cloud-based model API.

## 3. What is LangChain?

LangChain is a framework for building applications powered by language models.

It provides components for prompts, model integrations, output parsing, and chain composition.

## 4. What is a Prompt Template?

A prompt template defines the instructions sent to the language model.

It can contain variables that are filled with user input at runtime.

Example:

```python
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_template(
    "Answer this question: {question}"
)
```

The variable `question` is replaced with the actual user question.

## 5. What is a Chain?

A chain connects multiple operations into one workflow.

LangChain uses the pipe operator `|` to connect components.

Example:

```python
chain = prompt | llm | parser
```

The workflow is:

1. Format the prompt.
2. Send the formatted prompt to the LLM.
3. Parse the model response.

## 6. What is LCEL?

LCEL stands for LangChain Expression Language.

It provides a declarative way to compose LangChain components using expressions such as:

```python
chain = prompt | llm | parser
```

## 7. What is StrOutputParser?

`StrOutputParser` converts the model output into a regular string that can be used by the rest of the application.

## 8. What is Routing?

Routing means deciding which processing path should handle a user's request.

Our routing chain classifies requests into exactly three categories:

- `travel`: Travel planning and tourism requests.
- `support`: Technical support and troubleshooting requests.
- `other`: General questions outside the previous categories.

The classification is performed by the LLM.

## 9. What is RunnableBranch?

`RunnableBranch` selects an execution path based on conditions.

In this project:

- If the category is `travel`, execute the travel handler.
- If the category is `support`, execute the support handler.
- Otherwise, execute the other handler.

This allows the application to handle different types of requests using specialized chains.

## 10. What is RunnableLambda?

`RunnableLambda` converts a normal Python function into a LangChain Runnable.

This allows regular Python logic to participate in a LangChain workflow.

## 11. What is RunnablePassthrough?

`RunnablePassthrough` passes the original input through the chain without changing it.

We use it to preserve the user's original request while calculating its predicted category.

## 12. What is RunnableParallel?

`RunnableParallel` runs multiple Runnable operations using the same input and collects their outputs in a dictionary.

In our routing workflow, it helps preserve the original request while obtaining its predicted category.

## 13. What is Chaining?

Chaining means connecting multiple processing steps so that the output of one step becomes the input of another.

### Travel Handler

The travel handler uses a two-step chain:

1. Extract travel details such as destination, duration, interests, and special requirements.
2. Generate a practical day-by-day travel itinerary using the extracted details.

### Support Handler

The support handler uses a two-step chain:

1. Analyze the user's technical support problem.
2. Generate troubleshooting instructions based on the analysis.

### Other Handler

The other handler uses a single-step chain to answer general questions directly.

## 14. What is Streamlit?

Streamlit is a Python framework for building interactive web applications.

We use it to create the chatbot interface in the browser.

The terminal is used to start the application, while users interact with the chatbot through the web interface.

## 15. What is the Difference Between Routing and Chaining?

- Routing decides which processing path should handle a request.
- Chaining connects multiple operations within a processing path.

Our project combines both concepts: routing selects the correct handler, and chaining performs the handler's required steps.

## 16. Complete Project Workflow

```text
User Request
     |
     v
Routing Chain
     |
     v
Classify Request
     |
     v
RunnableBranch
     |
     +----------+----------+
     |          |          |
   Travel     Support     Other
     |          |          |
  Two Steps  Two Steps  One Step
     |          |          |
     +----------+----------+
                |
                v
          Final Response
                |
                v
         Streamlit Chat UI
```

## 17. Example Requests

| User Request | Expected Category |
|---|---|
| Plan a 3-day trip to Paris. | travel |
| How can I reset my password? | support |
| What is the tallest mountain in the world? | other |

## 18. Key Takeaways

- Ollama runs the language model locally.
- LangChain connects prompts, models, and output parsers.
- LCEL uses the pipe operator to compose chains.
- The routing chain classifies user requests.
- RunnableBranch selects the appropriate handler.
- Travel and Support use two-step chains.
- Other uses a single-step chain.
- Streamlit provides the browser-based chatbot interface.
