import os
import instructor

from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


groq_client = OpenAI(

    api_key=os.getenv("GROQ_API_KEY"),

    base_url="https://api.groq.com/openai/v1"
)


client = instructor.from_openai(
    groq_client
)