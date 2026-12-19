from handlers.travel_handler import handle_travel


request = "Plan a 3-day trip to Paris. I love museums and historical places."

response = handle_travel(request)

print("=" * 60)
print("TRAVEL REQUEST")
print(request)

print("\nTRAVEL ITINERARY")
print(response)
print("=" * 60)
