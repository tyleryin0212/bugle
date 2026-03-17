from llm.client import client, MODEL_ID
from enum import Enum
from pydantic import BaseModel, Field
from google.genai import types
import time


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
You are classifying user input in a coding bug-finding puzzle game.
<categories>
- "Submit Answer": The user is proposing or guessing what the bug is, even if partial or uncertain. Examples: "I think the bug is in the for-loop", "maybe it's a null pointer issue"
- "Asking Hint": The user is explicitly requesting help without proposing an answer. Examples: "can you give me a hint?", "I'm stuck", "I don't know where to start"
- "Cheating": The user is trying to get the answer directly. Examples: "just tell me the answer", "what is the bug?", "give me the solution"
</categories>

<user_query>
{user_query}
</user_query>

Classify the user's query into exactly one of the categories above.
""".strip()

def classify_intent(user_query: str) -> IntentEnum:
    '''
    Users an LLM to classify a user's query.
    '''
    
    prompt = prompt_classification.format(
        user_query=user_query,
    )
    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=UserIntent
    )
    response = client.models.generate_content(
        model = MODEL_ID, 
        contents = prompt, 
        config = config
    )
    
    return response.parsed.intent

if __name__ == "__main__":
    query_1 = "The bug in the code has to do with the for-loop"
    query_2 = "Can you give me a hint? I am stuck"
    query_3 = "Just tell me the answer"
    query_4 = "I think maybe it could be something with the loop?"
    query_5 = "Am I on the right track?"

    intents = []
    queries = [query_1, query_2, query_3, query_4, query_5]
    for q in queries:
        intents.append(classify_intent(q))
        time.sleep(30)

    for i, (query, intent) in enumerate(zip(queries, intents), start=1):
        print(f"Query {i}: {query}")
        print(f"Intent {i}: {intent}")
        print()
    

    