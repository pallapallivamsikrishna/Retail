import os
from datetime import datetime
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pymongo import MongoClient
from pymongo.errors import PyMongoError

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DATABASE = os.getenv("MONGO_DATABASE", "retail_chatbot")

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=1500)
database = client[MONGO_DATABASE]

app = FastAPI(title="Retail MongoDB Chatbot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str = Field(default="default", min_length=1, max_length=100)


class KnowledgeDocument(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=10000)
    category: str = Field(default="general", max_length=80)


def mongo_status() -> tuple[bool, str]:
    try:
        client.admin.command("ping")
        return True, "connected"
    except PyMongoError as error:
        return False, str(error)


def retrieve_documents(message: str) -> list[dict[str, Any]]:
    words = [word for word in message.lower().split() if len(word) > 2]
    if not words:
        return []
    query = {"$or": [{"title": {"$regex": word, "$options": "i"}} for word in words] + [{"content": {"$regex": word, "$options": "i"}} for word in words]}
    documents = database.knowledge.find(query).limit(5)
    return [{"title": item.get("title", "Untitled"), "content": item.get("content", ""), "category": item.get("category", "general")} for item in documents]


def previous_answer(session_id: str, message: str) -> dict[str, Any] | None:
    item = database.conversations.find_one(
        {"session_id": session_id, "role": "user", "message_normalized": message.strip().lower()},
        sort=[("created_at", -1)],
    )
    if not item:
        return None
    answer = database.conversations.find_one(
        {"session_id": session_id, "role": "assistant", "reply_to": item["_id"]}
    )
    if not answer:
        return None
    if not answer.get("matches", 0):
        return None
    return {"answer": answer["message"], "sources": answer.get("sources", []), "matches": answer.get("matches", 0), "remembered": True}


def conversation_context(session_id: str) -> list[dict[str, str]]:
    history = database.conversations.find({"session_id": session_id}).sort("created_at", -1).limit(10)
    return [{"role": item["role"], "message": item["message"]} for item in reversed(list(history))]


@app.get("/")
def home() -> dict[str, str]:
    return {"message": "Retail MongoDB Chatbot Running"}


@app.get("/health")
def health() -> dict[str, Any]:
    connected, detail = mongo_status()
    return {"service": "chatbot", "mongodb": detail, "ready": connected}


@app.get("/documents")
def documents() -> dict[str, Any]:
    connected, detail = mongo_status()
    if not connected:
        raise HTTPException(status_code=503, detail=f"MongoDB is not connected: {detail}")
    items = list(database.knowledge.find({}, {"_id": 0}).sort("created_at", -1).limit(50))
    return {"documents": items}


@app.post("/documents")
def add_document(document: KnowledgeDocument) -> dict[str, str]:
    connected, detail = mongo_status()
    if not connected:
        raise HTTPException(status_code=503, detail=f"MongoDB is not connected: {detail}")
    database.knowledge.insert_one({**document.model_dump(), "created_at": datetime.utcnow()})
    return {"message": "Knowledge document added"}


@app.post("/chat")
def chat(request: ChatRequest) -> dict[str, Any]:
    connected, detail = mongo_status()
    if not connected:
        raise HTTPException(status_code=503, detail=f"MongoDB is not connected: {detail}")
    remembered = previous_answer(request.session_id, request.message)
    if remembered:
        return remembered

    history = conversation_context(request.session_id)
    matches = retrieve_documents(request.message)
    if matches:
        answer = "\n\n".join(f"{item['title']}: {item['content']}" for item in matches)
    else:
        answer = "I could not find matching information in the MongoDB knowledge base. Add a knowledge document and try again."
        if history:
            answer += " I also checked this conversation, but found no earlier answer for this question."
    sources = [item["title"] for item in matches]
    user_record = database.conversations.insert_one({
        "session_id": request.session_id,
        "role": "user",
        "message": request.message,
        "message_normalized": request.message.strip().lower(),
        "created_at": datetime.utcnow(),
    })
    database.conversations.insert_one({
        "session_id": request.session_id,
        "role": "assistant",
        "message": answer,
        "reply_to": user_record.inserted_id,
        "sources": sources,
        "matches": len(matches),
        "created_at": datetime.utcnow(),
    })
    return {"answer": answer, "sources": sources, "matches": len(matches), "remembered": False}


@app.get("/history/{session_id}")
def history(session_id: str) -> dict[str, Any]:
    connected, detail = mongo_status()
    if not connected:
        raise HTTPException(status_code=503, detail=f"MongoDB is not connected: {detail}")
    return {"messages": conversation_context(session_id)}
