from handlers.support_handler import handle_support


request = "My laptop cannot connect to Wi-Fi. What should I do?"

response = handle_support(request)

print("=" * 60)
print("SUPPORT REQUEST")
print(request)

print("\nSUPPORT SOLUTION")
print(response)
print("=" * 60)
