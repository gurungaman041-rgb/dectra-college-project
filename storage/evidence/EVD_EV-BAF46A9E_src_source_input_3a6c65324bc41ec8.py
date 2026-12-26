import datetime
import random

# AI Chatbot
class MyAI:

    def __init__(self):
        self.name = "JARVIS"

    def respond(self, user_input):

        message = user_input.lower()

        if "hello" in message or "hi" in message:
            return "Hello! How can I help you today?"

        elif "your name" in message:
            return "I am JARVIS, your Python AI assistant."

        elif "time" in message:
            return datetime.datetime.now().strftime("%I:%M %p")

        elif "date" in message:
            return datetime.date.today().strftime("%d-%m-%Y")

        elif "how are you" in message:
            return "I am doing great! Ready to assist you."

        elif "help" in message:
            return "I can answer basic questions, tell time and date."

        elif "bye" in message:
            return "Goodbye! Have a nice day."

        else:
            return random.choice([
                "Interesting! Tell me more.",
                "I am learning. Can you explain further?",
                "I understand. What else would you like to know?"
            ])

# Start AI
ai = MyAI()

print("================================")
print("       JARVIS AI ASSISTANT")
print("================================")
print("Type 'bye' to exit.")

while True:

    user = input("\nYou: ")

    response = ai.respond(user)

    print("JARVIS:", response)

    if "bye" in user.lower():
        breakv