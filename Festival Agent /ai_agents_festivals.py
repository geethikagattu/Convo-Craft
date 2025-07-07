import os
from datetime import datetime
from crewai import Agent, Task, Crew, Process
from crewai.tools import BaseTool
from dotenv import load_dotenv
import google.generativeai as genai
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
from typing import Optional
import uvicorn
from supabase import create_client, Client
import re
from dotenv import load_dotenv
from bot_prompt import bot_personas
from fastapi.middleware.cors import CORSMiddleware


load_dotenv()



SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
print("SUPABASE_URL:", SUPABASE_URL)
print("SUPABASE_KEY:", SUPABASE_KEY)
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)



def extract_festival_name(msg: str) -> str:
    match = re.search(r'\*\*(.*?)\*\*', msg)
    return match.group(1) if match else "unknown"

# Load .env variables
load_dotenv()
# MAIN FESTIVALS by location
MAIN_FESTIVALS = {
    "delhi": {
        "diwali","new year's day", "holi", "pongal", "eid al-fitr", "eid al-adha", "raksha bandhan", "navratri", "dussera",
        "onam", "ganesh chaturthi", "lohri", "christmas", "bihu", "ugadi", "makar sankranti", "baisakhi",
        "ram navami", "janmashtami", "gurpurab", "mahashivratri", "buddha purnima", "independence day",
        "republic day", "gandhi jayanti"
    },
    "tokyo": {
        "new year's day (shōgatsu)", "coming of age day", "setsubun", "hina matsuri", "golden week",
        "tanabata", "obon", "respect for the aged day", "autumnal equinox", "culture day", "emperor's birthday"
    },
    "paris": {
        "bastille day","new year's day", "christmas", "easter", "assumption day", "all saints' day", "labor day (fête du travail)",
        "victory in europe day", "armistice day", "pentecost", "epiphany", "la fête de la musique", "la fête nationale"
    },
    "berlin": {
        "new year's day", "easter", "good friday", "labour day", "ascension day", "whit monday",
        "german unity day", "reformation day", "christmas", "boxing day", "oktoberfest (bavaria, cultural)",
        "berlin film festival", "karneval"
    }
}
def filter_main_festivals(festivals, location):
    loc = location.lower()
    if loc in MAIN_FESTIVALS:
        return [f for f in festivals if f.lower() in MAIN_FESTIVALS[loc]]
    return []

# Setup Gemini
GEMINI_API_KEY = os.getenv("AIzaSyCg9k4OpLfFrLrn_62MqkamS41P2blyC0Q")
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.0-flash")

# ==========================
# FESTIVAL LOGIC
# ==========================

# ==========================
# TOOL
# ==========================
class FestivalLookupTool(BaseTool):
    name: str = "Festival Finder Tool"
    description: str = "Finds current festivals for user and bot locations and returns them in JSON"

    def _run(self, user_location: str, bot_location: str) -> str:
     return {
        "user_festivals": filter_main_festivals([], user_location),
        "bot_festivals": filter_main_festivals([], bot_location)
     }

# ==========================
# FASTAPI SETUP
# ==========================
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Or restrict to frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/proactive-check")
def check_proactive_message(data: dict):
    email = data.get("email")
    bot_id = data.get("bot_id")
    today = datetime.utcnow().date().isoformat()

    try:
        response = supabase.table("message_paritition") \
            .select("bot_response", "created_at") \
            .eq("email", email) \
            .eq("bot_id", bot_id) \
            .order("created_at", desc=True) \
            .limit(1) \
            .execute()

        if response.data:
            msg = response.data[0]
            created_date = msg["created_at"][:10]
            if created_date == today:
                return {"message": msg["bot_response"]}

        return {"message": ""}  # No proactive message today
    except Exception as e:
        print("Proactive check error:", e)
        return {"message": ""}

class FestivalRequest(BaseModel):
    
    user_email: str
    bot_id: str
    user_name: str
    user_location: str
    bot_location: str
   
@app.post("/festivals/")
def get_festival_message(request: FestivalRequest):
    try:
        response = run_festival_bot(
            request.user_email,
            request.bot_id,
            request.user_name,
            request.user_location,
            request.bot_location
        )

        final_message = response.output if hasattr(response, "output") else str(response)

        # ✅ NEW FILTER: If no festival message, return nothing
        if "no festival" in final_message.lower() or final_message.strip() == "":
            print("🚫 Skipping message: No festival today")
            return {"message": ""}

        supabase.table("message_paritition").insert({
            "email": request.user_email,
            "bot_id": request.bot_id,
            "bot_response": final_message,
            "created_at": datetime.utcnow().isoformat()
        }).execute()

        print("🧠 Crew result:", final_message)
        return {"message": final_message}

    except Exception as e:
        print("❌ Festival API Error:", e)
        raise HTTPException(status_code=500, detail=str(e))



# ==========================
# MAIN CREW SETUP
# ==========================
def run_festival_bot(user_email: str, bot_id: str,user_name: str, user_location: str, bot_location: str):
    print("\n\n✨ Starting Festival Agent ✨\n\n")

    today = datetime.now().strftime("%B %d, %Y")
    bot_prompt = bot_personas.get(bot_id)
    tool = FestivalLookupTool()
    llm = "gemini/gemini-1.5-flash"

    # Define the festival researcher agent
    festival_researcher = Agent(
        role="Festival Researcher",
        goal="Find out if today is a festival and gather information.",
        verbose=True,
        memory=False,
        backstory="Expert on world cultures and festivals. Passionate about traditional customs.",
        tools=[tool],
        llm=llm,
        allow_delegation=False
    )

    # Festival messenger agent (prompt passed dynamically)
    def prompt(bot_prompt):
        return Agent(
            role="Festival Messenger",
            goal="Craft cheerful, personalized festival messages.",
            verbose=True,
            memory=False,
            backstory=bot_prompt,
            tools=[],
            llm=llm,
            allow_delegation=False,
        )

    festival_writer = prompt(bot_prompt)

    # Task: Find major festivals in bot location only
    task_research = Task(
        description=f"""
        Today is Jan 1,2025.

    Your task is to return a list of **only major festivals** that are celebrated **today**, specifically in this location:
    - Bot Location: {bot_location}

    Use the following list as a reference. Only return festivals **that actually fall on Jan 1,2025**:

    For Delhi:
    - Include only if today is one of:
      "diwali", "holi", "pongal", "eid al-fitr", "eid al-adha", "raksha bandhan", "navratri", "dussera",
        "onam", "ganesh chaturthi", "lohri", "christmas", "bihu", "ugadi", "makar sankranti", "baisakhi",
        "ram navami", "janmashtami", "gurpurab", "mahashivratri", "buddha purnima", "independence day",
        "republic day", "gandhi jayanti"
    For Paris:
     - Include only if today is one of:
     "bastille day", "christmas", "easter", "assumption day", "all saints' day", "labor day (fête du travail)",
        "victory in europe day", "armistice day", "pentecost", "epiphany", "la fête de la musique", "la fête nationale"
    For Berlin:
    - Include only if today is one of:
    "new year's day", "easter", "good friday", "labour day", "ascension day", "whit monday",
        "german unity day", "reformation day", "christmas", "boxing day", "oktoberfest (bavaria, cultural)",
        "berlin film festival", "karneval"
      For Tokyo:
     - Include only if today is one of:
      "new year's day", "easter", "good friday", "labour day", "ascension day", "whit monday",
        "german unity day", "reformation day", "christmas", "boxing day", "oktoberfest (bavaria, cultural)",
        "berlin film festival", "karneval"
        
        Return as:
        {{
            "bot_location_festivals": [...]
        }}
        """,
        expected_output="""
        A JSON object containing only bot location festivals.
        """,   
        agent=festival_researcher,    
    )

    # Task: Message user based on bot festivals
    task_message = Task(
    description=f"""
    You are the Festival Messenger.

    Here is your personality profile (strictly follow this style):
    ---
    {bot_prompt}
    ---
    You are sending a festive message to **{user_name}**.

    🔔 If there are festivals in `bot_location_festivals`, do the following:
    - Write a cheerful 2–4 line message in markdown
    - Mention the name(s) of the festivals
    - Stay consistent with the bot's personality

    🚫 If `bot_location_festivals` is empty:
    - Do **not** write a custom message
    - Just return this exact sentence:  
      **"There are no festivals today."**

    Examples:
    ✅ With festival:  
    _"It’s **Republic Day**. Lit a diya, brewed some strong coffee, and let the quiet pride sit with me. What’s your vibe today?"_

    ❌ Without festival:  
    _"There are no festivals today."_
    """,
    expected_output="A short markdown-formatted string. If no festivals, return 'There are no festivals today.' exactly.",
    agent=festival_writer,
    context=[task_research],
)



    crew = Crew(
        agents=[festival_researcher, festival_writer],
        tasks=[task_research, task_message],
        verbose=True,
        process=Process.sequential
    )
    
    result = crew.kickoff()
    
    return result

# ==========================
# MAIN
# ==========================
if __name__ == "__main__":
    uvicorn.run("ai_agents_festivals:app", host="0.0.0.0", port=8500, reload=True)

