
from pymongo import MongoClient
from groq import Groq
from dotenv import load_dotenv
import os
import json

# Step 1: Load environment variables
load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is not set.")

# Step 2: Initialize Groq
llm = Groq(api_key=api_key)

# Step 3: Connect to MongoDB
mongo = MongoClient("mongodb://localhost:27017/")

# Step 4: Select database and collection
db = mongo["training_center"]
trainees = db["trainees"]

try:
    # Step 5: Retrieve trainee records
    data = list(trainees.find({}))
    mongo_data = json.dumps(data, default=str)

    print("Trainee records loaded:", len(data))
    print("Ask questions about the trainees.")
    print("Type 'exit' to quit.")

    # Step 6: Keep accepting questions
    while True:
        question = input("\nYou: ").strip()

        # Exit the chatbot
        if question.lower() in ["exit", "quit"]:
            print("Chatbot: Goodbye!")
            break

        # Ignore empty input
        if not question:
            print("Chatbot: Please enter a question.")
            continue

        # Step 7: Send the question and MongoDB data to Groq
        response = llm.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Answer questions using only the given MongoDB data. "
                        "If the answer is not present in the data, say so. "
                        "Respond in simple natural language."
                    )
                },
                {
                    "role": "user",
                    "content": f"""
                    MongoDB Data:
                    {mongo_data}

                    Question: {question}
                    """
                }
            ]
        )

        # Step 8: Display the answer
        answer = response.choices[0].message.content
        print(f"\nChatbot: {answer}")

finally:
    # Step 9: Close MongoDB connection
    mongo.close()
