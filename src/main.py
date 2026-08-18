import os
import json
import time
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, ValidationError
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

client = OpenAI(
    base_url=os.getenv("LLM_BASE_URL"),
    api_key=os.getenv("LLM_API_KEY"),
    timeout=30.0, 
    max_retries=2
)

class TriageInput(BaseModel):
    text: str = Field(..., max_length=2000)

class TriageOutput(BaseModel):
    category: str
    urgency: str
    confidence: float
    reason: str

def log_quarantine(input_text, error, prompt_version, raw_output):
    os.makedirs('logs', exist_ok=True)
    with open('logs/quarantine.jsonl', 'a', encoding='utf-8') as f:
        log_entry = {
            "time": time.time(),
            "input": input_text,
            "error": str(error),
            "prompt_version": prompt_version,
            "raw_output": raw_output
        }
        f.write(json.dumps(log_entry) + '\n')

@app.post("/triage")
async def process_triage(req: TriageInput):
    if os.getenv("LLM_ENABLED") == "false":
        return TriageOutput(category="other", urgency="normal", confidence=1.0, reason="Kill switch active")
        
    if os.getenv("LLM_STUB") == "1":
        return TriageOutput(category="bug", urgency="high", confidence=0.9, reason="Stub mode active")

    with open('prompts/triage-v1.md', 'r', encoding='utf-8') as f:
        system_prompt = f.read()

    start_time = time.time()
    
    def get_model_response(msgs):
        return client.chat.completions.create(
            model=os.getenv("LLM_MODEL"),
            messages=msgs,
            temperature=0.0
        )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": req.text}
    ]

    repair_count = 0
    try:
        res = get_model_response(messages)
        raw_output = res.choices[0].message.content
        clean_json = raw_output.replace("```json", "").replace("```", "").strip()
        
        try:
            parsed_data = json.loads(clean_json)
            validated_data = TriageOutput(**parsed_data)
        except (json.JSONDecodeError, ValidationError) as e:
            repair_count += 1
            repair_msg = f"Rejected: {str(e)}. Return only corrected JSON matching the schema."
            messages.append({"role": "assistant", "content": raw_output})
            messages.append({"role": "user", "content": repair_msg})
            
            res = get_model_response(messages)
            raw_output = res.choices[0].message.content
            clean_json = raw_output.replace("```json", "").replace("```", "").strip()
            
            try:
                parsed_data = json.loads(clean_json)
                validated_data = TriageOutput(**parsed_data)
            except (json.JSONDecodeError, ValidationError) as final_e:
                log_quarantine(req.text, final_e, "v1", raw_output)
                raise HTTPException(status_code=422, detail="Validation failed after repair")

        duration_ms = round((time.time() - start_time) * 1000, 2)
        print(f"LOG: v1 | {os.getenv('LLM_MODEL')} | in:{res.usage.prompt_tokens} out:{res.usage.completion_tokens} | {duration_ms}ms | rep:{repair_count}")

        return validated_data

    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))