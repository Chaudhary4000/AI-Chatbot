from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from groq import Groq
from pymongo import MongoClient

import certifi
import requests
from datetime import datetime

import os
from dotenv import load_dotenv
load_dotenv()

# ------------------ FASTAPI ------------------
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

# ------------------ GOOGLE SEARCH ------------------
GOOGLE_API_KEY   = os.getenv("GOOGLE_API_KEY")
SEARCH_ENGINE_ID = os.getenv("SEARCH_ENGINE_ID")

def google_search(query):
    try:
        url = "https://www.googleapis.com/customsearch/v1"
        params = {"key": GOOGLE_API_KEY, "cx": SEARCH_ENGINE_ID, "q": query, "num": 3}
        res = requests.get(url, params=params).json()

        if "items" not in res:
            return None

        answers = []
        for item in res["items"]:
            title   = item.get("title", "")
            snippet = item.get("snippet", "").replace("\n", " ")
            link    = item.get("link", "")
            answers.append(f"• {title}\n{snippet}\n{link}")

        return "\n\n".join(answers)

    except:
        return None


# ------------------ WEATHER ------------------
def get_weather():
    try:
        WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
        url = f"https://api.openweathermap.org/data/2.5/weather?q=Bhopal&appid={WEATHER_API_KEY}&units=metric"
        res = requests.get(url).json()

        temp = res["main"]["temp"]
        desc = res["weather"][0]["description"]

        return f"Today's weather in Bhopal is {desc} with temperature {temp}°C."
    except:
        return "Weather service not working right now."


# ------------------ MONGODB ------------------
mongo_url = os.getenv("MONGO_URL")

client           = None
db               = None
collection       = None
profile_collection = None

try:
    client = MongoClient(
        mongo_url,
        tls=True,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=5000
    )

    db                 = client["chatbotDB"]
    collection         = db["chats"]
    profile_collection = db["profile"]

    print("✅ MongoDB Connected")

except Exception as e:
    print("❌ MongoDB Error:", e)


# ------------------ TRAINED DATA FUNCTION ------------------
def get_trained_answer(user_msg):
    if db is None:
        return None

    training = db["training_data"]
    result   = training.find_one({"question": user_msg.lower().strip()})

    if result:
        return result["answer"]

    return None


# ------------------ GROQ ------------------
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))


# ------------------ HOME ------------------
@app.get("/")
def home():
    return FileResponse("index.html")

@app.get("/script.js")
def script():
    return FileResponse("script.js")

@app.get("/admin")
def admin_page():
    return FileResponse("admin.html")


# ------------------ CHAT ------------------
@app.post("/chat")
async def chat(body: dict):

    user_msg = body.get("message", "").strip()

    if not user_msg:
        return {"reply": "Type something."}

    msg = user_msg.lower()

    # 1 - TRAINED DATA CHECK
    trained = get_trained_answer(user_msg)
    if trained:
        return {"reply": trained}

    # 2 - WEATHER
    if "weather" in msg or "temperature" in msg:
        return {"reply": get_weather()}

    # 3 - PROFILE
    profile = None
    if profile_collection is not None:
        profile = profile_collection.find_one({"name": "Dharmu"})

    # 4 - PERSONAL QUESTIONS
    personal_keywords = [
        "dharmu", "your name", "who are you", "skills", "friends",
        "education", "experience", "developer", "developed", "who made",
        "who created", "who built", "about you", "tell me about"
    ]

    is_personal = any(kw in msg for kw in personal_keywords)

    if is_personal and profile:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": f"""
You are Dharmu's personal AI assistant, developed by Dharmendra Chaudhary.

Name: {profile.get('name')}
Developed By: Dharmendra Chaudhary
Role: Software Developer
Skills: {', '.join(profile.get('skills', []))}
Education: {profile.get('education')}
Experience: {profile.get('experience')}

Rules:
- Always answer using this data only
- Do NOT make up answers
- Always reply in English
- If asked who developed you, say: I was developed by Dharmendra Chaudhary, a Software Developer
"""
                },
                {"role": "user", "content": user_msg}
            ]
        )
        reply = response.choices[0].message.content

    else:
        # 5 - GOOGLE SEARCH
        result = google_search(user_msg)

        if result:
            reply = f"🔍 Search Result:\n\n{result}"
        else:
            # 6 - AI FALLBACK
            response = groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": "You are a helpful AI assistant. Answer clearly and concisely."},
                    {"role": "user", "content": user_msg}
                ]
            )
            reply = response.choices[0].message.content

    # 7 - AUTO TRAINING
    if db is not None:
        db["training_data"].insert_one({
            "question": user_msg.lower().strip(),
            "answer": reply
        })

    # 8 - SAVE CHAT
    if collection is not None:
        collection.insert_one({
            "user_msg": user_msg,
            "ai_reply": reply,
            "timestamp": datetime.now()
        })

    return {"reply": reply}


# ------------------ INSERT PROFILE ------------------
def insert_profile_if_not_exists():
    if profile_collection is None:
        return

    if profile_collection.count_documents({}) == 0:
        profile_collection.insert_one({
            "name": "Dharmu",
            "full_name": "Dharmendra Chaudhary",
            "developed_by": "Dharmendra Chaudhary",
            "role": "Software Developer",
            "skills": ["React", ".NET", "JavaScript", "Python", "FastAPI"],
            "friends": ["Harsh", "Manoj", "Dev", "Abhishek", "Vikas"],
            "education": "BCA",
            "experience": "Software Developer since 2024"
        })
        print("✅ Profile inserted")

insert_profile_if_not_exists()