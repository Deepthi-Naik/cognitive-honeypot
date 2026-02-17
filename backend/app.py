from fastapi import FastAPI, Form
from fastapi.middleware.cors import CORSMiddleware
from transformers import pipeline

app = FastAPI()

# Allow frontend to talk to backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load sentiment model
sentiment_model = pipeline("sentiment-analysis")

@app.post("/chat")
def chat(message: str = Form(...)):
    sentiment = sentiment_model(message)[0]

    reply = generate_reply(message)

    return {
        "reply": reply,
        "emotion": sentiment["label"],
        "confidence": round(sentiment["score"], 2)
    }

def generate_reply(msg):
    msg = msg.lower()

    if "password" in msg:
        return "The admin mentioned it once… but I don’t remember clearly."
    if "login" in msg:
        return "Login module is unstable right now."
    if "access" in msg:
        return "Access requests usually need approval."
    if "server" in msg:
        return "Server load is unusually high today."

    return "Can you clarify what you’re trying to do?"
