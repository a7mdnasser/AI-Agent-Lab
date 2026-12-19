"""Backend chain: routing and conditional handler execution."""

from langchain_core.runnables import (
    RunnableBranch,
    RunnableLambda,
    RunnablePassthrough,
    RunnableParallel
)

from routing import routing_chain

from handlers.travel_handler import handle_travel
from handlers.support_handler import handle_support
from handlers.other_handler import handle_other


# Step 1: Classify the request and preserve the original input

router_chain = RunnableParallel({
    "category": (
        RunnableLambda(
            lambda user_input: {"user_input": user_input}
        )
        | routing_chain
    ),
    "user_input": RunnablePassthrough()
})


# Step 2: Select the appropriate handler

branch = RunnableBranch(
    (
        lambda x: x["category"] == "travel",
        RunnableLambda(
            lambda x: handle_travel(x["user_input"])
        )
    ),
    (
        lambda x: x["category"] == "support",
        RunnableLambda(
            lambda x: handle_support(x["user_input"])
        )
    ),
    RunnableLambda(
        lambda x: handle_other(x["user_input"])
    )
)


# Step 3: Combine routing and branching

assistant_chain = router_chain | RunnableParallel({
    "category": RunnableLambda(
        lambda x: x["category"]
    ),
    "response": branch
})
