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
    """Extract and validate a name, course, or age filter."""
    response = llm.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "Extract a search filter from the user's question. "
                    "Return only a JSON object. "
                    "Use 'name' for an exact name, 'course' for an exact course, "
                    "or 'age_gt' for an age strictly greater than a number. "
                    "Examples: "
                    '{"name": "Kavya"}, '
                    '{"course": "Python"}, '
                    '{"age_gt": 27}. '
                    "If no supported filter applies, return {}. "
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

    if not isinstance(parsed_filter, dict):
        return {}

    safe_filter = {}

    for field in ("name", "course"):
        value = parsed_filter.get(field)
        if isinstance(value, str) and value.strip():
            safe_filter[field] = value.strip()

    age_gt = parsed_filter.get("age_gt")
    if isinstance(age_gt, int) and not isinstance(age_gt, bool):
        safe_filter["age"] = {"$gt": age_gt}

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
  