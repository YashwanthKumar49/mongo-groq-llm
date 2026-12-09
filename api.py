from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app import process_question

app = FastAPI(title="Trainee Chatbot API")


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)


@app.post("/chat")
def chat(request: ChatRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Please enter a question.",
        )

    try:
        answer = process_question(question)
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="The chatbot could not process the question.",
        )

    return {
        "question": question,
        "answer": answer,
    }