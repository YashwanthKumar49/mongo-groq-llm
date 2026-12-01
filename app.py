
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
    # Step 5: Retrieve all trainee records
    data = list(trainees.find({}))

    print("Total trainees retrieved:", len(data))

    # Step 6: Convert MongoDB data into JSON
    mongo_data = json.dumps(data, default=str)

    # Step 7: Accept user question
    question = input("\nAsk your question: ")

    # Step 8: Send question and database data to Groq
    response = llm.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "Answer questions using only the given MongoDB data. "
                    "If information is unavailable, clearly say so. "
                    "Always respond in simple natural language."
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

    # Step 9: Display AI response
    print("\nGroq AI Response:")
    print(response.choices[0].message.content)

finally:
    # Step 10: Close MongoDB connection
    mongo.close()
