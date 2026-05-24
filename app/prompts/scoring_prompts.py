import json

TRUST_SCORE_PROMPT = """
You are a fair and intelligent credit analyst for young graduates in India.

Analyze the following transaction data and generate a Trust Score between 300 and 900.

Transaction Data:
{data_summary}

Guidelines:
- Consistent bill payments, regular salary credits, and stable balance = higher score
- Irregular spending, low balance, many small UPI transfers = lower score
- Be realistic for a fresh graduate (most scores between 550-780)

Return your response in this exact JSON format:
{{
  "score": 680,
  "stability_signals": ["Pays phone bill on same date every month", "Steady average balance", "Regular small UPI transactions"],
  "risk_signals": ["Few large impulsive spends", "Low savings pattern"],
  "tips": [
    "Maintain minimum balance above ₹5000",
    "Pay all bills before due date",
    "Reduce frequent small UPI transfers to friends"
  ]
}}

Only return valid JSON. No extra text.
"""

def get_scoring_prompt(data_summary: dict) -> str:
    return TRUST_SCORE_PROMPT.format(data_summary=json.dumps(data_summary, indent=2))
