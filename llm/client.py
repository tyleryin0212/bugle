from dotenv import load_dotenv
load_dotenv()

from google import genai
client = genai.Client()
MODEL_ID = "gemini-2.0-flash"