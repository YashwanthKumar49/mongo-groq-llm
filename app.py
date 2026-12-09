from pymongo import MongoClient
from groq import Groq
from dotenv import load_dotenv
import os
import json

load_dotenv()

# -----------------------------
# Configuration and connections
# -----------------------------

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY is not set.")

llm = Groq(api_key=api_key)

mongo = MongoClient("mongodb://localhost:27017/")
db = mongo["training_center"]
trainees = db["trainees"]


# -----------------------------
# Extract and validate options
# -----------------------------

def get_search_options(question):
    """Extract and validate filters, sorting, and result limits."""
    response = llm.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "Extract search options from the user's question. "
                    "Return only a JSON object. "
                    "Use 'name' for an exact trainee name and 'course' "
                    "for an exact course. "
                    "Use 'age_gt' for an age strictly greater than a number, "
                    "or 'age_lt' for an age strictly less than a number. "
                    "Use 'sort_by': 'age' when the user asks to sort by age. "
                    "Use 'sort_order': 'asc' for youngest-to-oldest or "
                    "'desc' for oldest-to-youngest. "
                    "Use 'limit' for the requested number of results. "
                    "For 'oldest' or 'highest age', use descending age order. "
                    "For 'youngest' or 'lowest age', use ascending age order. "
                    "Examples: "
                    '{"name": "Kavya"}, '
                    '{"course": "Python", "age_gt": 25}, '
                    '{"sort_by": "age", "sort_order": "desc", "limit": 3}. '
                    "If an option does not apply, omit it. "
                    "Do not include MongoDB operators or unsupported fields."
                ),
            },
            {"role": "user", "content": question},
        ],
    )

    raw_options = response.choices[0].message.content.strip()

    try:
        parsed_options = json.loads(raw_options)
    except json.JSONDecodeError:
        return {}

    if not isinstance(parsed_options, dict):
        return {}

    safe_options = {}

    # Validate name and course.
    for field in ("name", "course"):
        value = parsed_options.get(field)
        if isinstance(value, str) and value.strip():
            safe_options[field] = value.strip()

    # Validate age conditions.
    age_conditions = {}

    age_gt = parsed_options.get("age_gt")
    if isinstance(age_gt, int) and not isinstance(age_gt, bool):
        age_conditions["$gt"] = age_gt

    age_lt = parsed_options.get("age_lt")
    if isinstance(age_lt, int) and not isinstance(age_lt, bool):
        age_conditions["$lt"] = age_lt

    if age_conditions:
        safe_options["age"] = age_conditions

    # Allow sorting only by age, with an approved direction.
    sort_by = parsed_options.get("sort_by")
    sort_order = parsed_options.get("sort_order")

    if sort_by == "age":
        safe_options["sort_by"] = "age"

        if sort_order in ("asc", "desc"):
            safe_options["sort_order"] = sort_order
        else:
            safe_options["sort_order"] = "asc"

    # Validate that the requested limit is a positive integer.
    limit = parsed_options.get("limit")
    if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0:
        safe_options["limit"] = limit

    return safe_options


# -----------------------------
# Search MongoDB
# -----------------------------

def search_trainees(options):
    """Search trainee records using validated options."""
    search_filter = {
        field: options[field]
        for field in ("name", "course", "age")
        if field in options
    }

    cursor = trainees.find(search_filter, {"_id": 0})

    if options.get("sort_by") == "age":
        direction = 1 if options.get("sort_order", "asc") == "asc" else -1
        cursor = cursor.sort("age", direction)

    limit = options.get("limit")
    if limit:
        cursor = cursor.limit(limit)

    return list(cursor)


# -----------------------------
# Generate answer with Groq
# -----------------------------

def generate_answer(question, matching_records):
    """Generate a response using only the matching trainee records."""
    mongo_data = json.dumps(matching_records, default=str)

    response = llm.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "Answer the user's question using only the trainee "
                    "records provided. Do not invent or assume details. "
                    "If the records do not contain the answer, say so."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Question: {question}\n\n"
                    f"Trainee records: {mongo_data}"
                ),
            },
        ],
    )

    return response.choices[0].message.content


# -----------------------------
# Process one chatbot question
# -----------------------------

def process_question(question):
    """Process one question and return the chatbot's answer."""
    options = get_search_options(question)

    # Make sure the question includes a supported search request.
    if not any(
        field in options
        for field in ("name", "course", "age", "sort_by", "limit")
    ):
        return (
            "Please specify a trainee name, course, age condition, "
            "or sorting request."
        )

    matching_records = search_trainees(options)

    if not matching_records:
        return "I couldn't find matching trainee records."

    return generate_answer(question, matching_records)


# -----------------------------
# Run the chatbot in the terminal
# -----------------------------

def main():
    """Run the chatbot in the terminal."""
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

            answer = process_question(question)
            print(f"Chatbot: {answer}")

    finally:
        mongo.close()


if __name__ == "__main__":
    main()