from routing import route_request


test_requests = [
    "Plan a 3-day trip to Paris.",
    "How can I reset my password?",
    "What is the tallest mountain in the world?"
]


for request in test_requests:

    category = route_request(request)

    print("-" * 50)
    print("User Request:", request)
    print("Predicted Category:", category)
