from handlers.other_handler import handle_other


request = "What is the tallest mountain in the world?"

response = handle_other(request)

print("=" * 60)
print("GENERAL REQUEST")
print(request)

print("\nGENERAL RESPONSE")
print(response)
print("=" * 60)
