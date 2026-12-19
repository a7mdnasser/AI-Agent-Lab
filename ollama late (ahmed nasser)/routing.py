"""LLM-based request routing."""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from llm import get_llm


llm = get_llm()


routing_prompt = ChatPromptTemplate.from_template(
    """
    You are a request classification assistant.

    Classify the user's request into exactly one of these categories:

    - travel: Requests related to trips, travel planning, destinations,
      hotels, flights, and tourism.
    - support: Requests related to technical support, troubleshooting,
      account problems, and product assistance.
    - other: Any request that does not belong to travel or support.

    Return ONLY the category name:
    travel, support, or other.

    User Request:
    {user_input}
    """
)


output_parser = StrOutputParser()


routing_chain = routing_prompt | llm | output_parser


def route_request(user_input: str) -> str:
    """Classify a user request and return its category."""

    result = routing_chain.invoke(
        {"user_input": user_input}
    )

    category = result.strip().lower()

    if category not in ["travel", "support", "other"]:
        raise ValueError(
            f"Invalid routing category returned: {category}"
        )

    return category
