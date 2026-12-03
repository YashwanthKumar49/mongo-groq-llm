from pymongo import MongoClient
from groq import Groq
from dotenv import load_dotenv
import os
import json

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY is not set.")

llm = Groq(api_key=api_key)

mongo = MongoClient("mongodb://localhost:27017/")
db = mongo["training_center"]
trainees = db["trainees"]


def get_search_filter(question):
    """Ask Groq for a simple name/course filter, then validate it."""
    response = llm.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "Extract a MongoDB search filter from the user's question. "
                    "Only use the fields 'name' or 'course'. "
                    "Return only a JSON object like "
                    '{"name": "Kavya"} or {"course": "Python"}. '
                    "If no name or course filter applies, return {}. "
                    "Do not include MongoDB operators or other fields."
                ),
            },
            {"role": "user", "content": question},
        ],
    )

    raw_filter = response.choices[0].message.content.strip()
    try:
        parsed_filter = json.loads(raw_filter)
    except json.JSONDecodeError:
        return {}

    # Allow only simple string filters for approved fields.
    if not isinstance(parsed_filter, dict):
        return {}

    safe_filter = {}
    for field in ("name", "course"):
        value = parsed_filter.get(field)
        if isinstance(value, str) and value.strip():
            safe_filter[field] = value.strip()

    return safe_filter


try:
    print("Ask questions about the trainees.")
    print("Type 'exit' to quit.")

    while True:
        question = input("\nYou: ").strip()

        if question.lower() in ["exit", "quit"]:
            print("Chatbot: Goodbye!")
            break

        if not question:
            print("Chatbot: Please enter a question.")
            continue

        search_filter = get_search_filter(question)
        if not search_filter:
            print("Chatbot: Please specify a trainee name or course.")
            continue

        matching_records = list(trainees.find(search_filter, {"_id": 0}))

        if not matching_records:
            print("Chatbot: I couldn't find matching trainee records.")
            continue

        mongo_data = json.dumps(matching_records, default=str)

        response = llm.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Answer using only the provided MongoDB records. "
                        "If the records do not contain the answer, say so. "
                        "Respond in simple natural language."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Records:\n{mongo_data}\n\nQuestion: {question}",
                },
            ],
        )

        print(f"\nChatbot: {response.choices[0].message.content}")

finally:
    mongo.close()
  