# FlyRank Week 7 - Triage API

This is my submission for the Week 7 LLM API assignment. It's a FastAPI endpoint that classifies incoming support messages so they land on the right team.

## Contract & Setup
- **Provider:** OpenRouter (`openrouter/free`)
- **Env variables:** `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_STUB`, `LLM_ENABLED`
- **Timeout:** Explicitly set to 30.0 seconds so it doesn't hang.
- **Retries:** Max 2 retries, handled by the official OpenAI Python SDK.

## Eval Score
I ran my 8 test cases from the `evals/cases.json` file.
**Score:** 8/8 matched (Prompt v1)

## Cost Estimate
A typical request uses about 250 input tokens and 40 output tokens. 
If this handled 10,000 requests a day on a paid model like gpt-4o-mini, it would cost around $0.60 per day. Since I'm using the OpenRouter free tier, it costs $0.

## How to test it locally
```bash
curl -X POST "[http://127.0.0.1:8000/triage](http://127.0.0.1:8000/triage)" \
-H "Content-Type: application/json" \
-d '{"text": "The app crashes every time I open the dashboard."}'