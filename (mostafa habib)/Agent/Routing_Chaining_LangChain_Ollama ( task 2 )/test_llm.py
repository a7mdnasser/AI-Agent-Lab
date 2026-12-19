from llm import get_llm

llm = get_llm()

response = llm.invoke(
    "Reply with exactly: Our project is ready"
)

print(response.content)
