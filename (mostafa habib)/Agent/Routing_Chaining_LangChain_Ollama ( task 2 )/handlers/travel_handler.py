"""Travel handler using a two-step LangChain chain."""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from llm import get_llm


llm = get_llm()
parser = StrOutputParser()


# Step 1: Extract travel information

extract_prompt = ChatPromptTemplate.from_template(
    """
    Extract the following information from the user's travel request:

    - Destination
    - Duration
    - Interests
    - Special requirements

    If any information is missing, write "Not specified".

    User Request:
    {user_input}
    """
)

extract_chain = extract_prompt | llm | parser


# Step 2: Generate the travel itinerary

itinerary_prompt = ChatPromptTemplate.from_template(
    """
    You are a professional travel planner.

    Use the following extracted travel details:

    {travel_details}

    Create a practical itinerary organized day by day.

    Include:
    - Suggested activities
    - Places to visit
    - Useful travel tips

    Do not invent confirmed bookings or reservations.
    """
)


# Combine both steps into one chain

travel_chain = (
    {
        "travel_details": extract_chain
    }
    | itinerary_prompt
    | llm
    | parser
)


def handle_travel(user_input: str) -> str:
    """Handle travel-related requests."""

    return travel_chain.invoke(
        {"user_input": user_input}
    )
