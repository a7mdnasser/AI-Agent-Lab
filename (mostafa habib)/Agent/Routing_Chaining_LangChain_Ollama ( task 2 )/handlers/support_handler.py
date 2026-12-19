"""Technical support handler using a two-step chain."""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from llm import get_llm


llm = get_llm()

parser = StrOutputParser()


# Step 1: Analyze the user's support request

analysis_prompt = ChatPromptTemplate.from_template(
    """
    You are a technical support problem analyzer.

    Carefully analyze the exact problem described by the user.

    Extract:
    - Request type: account, password, network, hardware,
      software, or another support category.
    - Product, service, or account involved.
    - Exact problem described by the user.
    - Relevant symptoms or error messages.
    - Missing information.

    IMPORTANT:
    - Never assume the problem is about a device or Wi-Fi.
    - Never invent a product, service, or problem.
    - Preserve the user's actual request.
    - If information is missing, write "Not specified".

    User Request:
    {user_input}
    """
)


analysis_chain = analysis_prompt | llm | parser


# Step 2: Generate a relevant troubleshooting solution

solution_prompt = ChatPromptTemplate.from_template(
    """
    You are a professional technical support assistant.

    Analyze the following support request information:

    {problem_analysis}

    Provide a solution that directly addresses the actual problem.

    Instructions:
    - Do not change the problem into a different issue.
    - Do not assume details that were not provided.
    - Give clear, numbered, practical steps.
    - Start with simple and safe solutions.
    - If the request is about resetting a password:
      1. Open the official website or application.
      2. Select "Forgot Password".
      3. Follow the verification instructions.
      4. Create a strong new password.
      5. Contact official support if recovery fails.
    - Never ask the user to share their password or verification code.
    - Explain what to do if the problem continues.
    """
)


# Combine both steps

support_chain = (
    {
        "problem_analysis": analysis_chain
    }
    | solution_prompt
    | llm
    | parser
)


def handle_support(user_input: str) -> str:
    """Handle technical support requests."""

    return support_chain.invoke(
        {"user_input": user_input}
    )
