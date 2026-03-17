from dotenv import load_dotenv
load_dotenv()

from llm.client import client, MODEL_ID
from enum import Enum
from pydantic import BaseModel, Field
from google.genai import types
from llm.client import client, MODEL_ID

class IntentEnum (str, Enum): 
    ''' 
    Defines the allowed values for the "intent" state. 
    '''
    SUBMIT_ANSWER = "Submit Answer"
    ASKING_HINT = "Asking Hint"
    CHEATING = "Cheating"
    
class UserIntent(BaseModel):
    '''
    Defines the expected response schema for the intent classification.
    '''
    intent: IntentEnum = Field(description="The intent of the user's query")
    
prompt_classification = """
Classify the user's query into one of the following categories. 
<categories>
{categories}
</categories>

<user_query>
{user_query}
</user_query>
""".strip()

def classify_intent(user_query: str) -> IntentEnum:
    '''
    Users an LLM to classify a user's query.
    '''
    
    prompt = prompt_classification.format(
        user_query=user_query,
        categories=[intent.value for intent in IntentEnum]
    )
    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=UserIntent
    )
    response = clients.models.generate_content(
        model = MODEL_ID, 
        contents = prompt, 
        config = config
    )
    
    return response.parsed.intent


    

    