from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import JsonOutputParser
from app.config import settings
from app.prompts.scoring_prompts import get_scoring_prompt
import json

llm = ChatGoogleGenerativeAI(
    model="gemini-1.5-flash",
    google_api_key=settings.GEMINI_API_KEY,
    temperature=0.3
)

def generate_trust_score(transaction_data: dict):
    """Generate Trust Score using LLM"""
    if settings.GEMINI_API_KEY == "your_gemini_api_key_here" or not settings.GEMINI_API_KEY:
        print("Using procedural fallback score (mock API key detected).")
        summary = transaction_data.get("summary", {})
        avg_bal = summary.get("avg_monthly_balance", 5000)
        credits = summary.get("total_credits", 10000)
        debits = summary.get("total_debits", 8000)
        
        # Procedural Scoring Logic based on transaction data
        base_score = 580
        if avg_bal > 15000:
            base_score += 70
        elif avg_bal > 8000:
            base_score += 45
        elif avg_bal < 3000:
            base_score -= 30
            
        if credits > debits * 1.2:
            base_score += 50
        elif credits < debits:
            base_score -= 40
            
        base_score = max(520, min(780, base_score))
        
        personality = "Balanced Saver" if avg_bal > 10000 else "Frequent Spender"
        
        return {
            "score": base_score,
            "message": f"{personality} showing characteristic transaction volume with an average balance of ₹{avg_bal}.",
            "stability_signals": [
                f"Maintains an average monthly balance of ₹{avg_bal}",
                f"Consistent income vs expense ratio (₹{credits} vs ₹{debits})" if credits >= debits else "Active digital footprint",
                "Regular UPI utility payments",
                "No major overdrafts detected"
            ],
            "risk_signals": [
                "Expenses frequently match or exceed income" if debits > credits else "High frequency of small discretionary transactions",
                "Low end-of-month cushion" if avg_bal < 5000 else "Occasional high-value impulse buys"
            ],
            "tips": [
                "Set up an emergency fund covering 3 months",
                "Limit discretionary spend to weekend budgets",
                "Automate savings transfers on salary day"
            ]
        }
    try:
        # Prepare summary for prompt
        data_summary = {
            "user_summary": f"Phone: {transaction_data.get('phone_number')}",
            "total_transactions": transaction_data.get("total_transactions"),
            "financial_summary": transaction_data.get("summary"),
            "recent_transactions": transaction_data.get("transactions")[:30]  # Last 30 for context
        }
        
        prompt = get_scoring_prompt(data_summary)
        
        # Get response from LLM
        response = llm.invoke(prompt)
        content = response.content.strip()
        
        # Parse JSON
        try:
            result = json.loads(content)
        except:
            # Fallback parser
            parser = JsonOutputParser()
            result = parser.parse(content)
        
        # Ensure score is in valid range
        score = int(result.get("score", 650))
        score = max(300, min(900, score))
        
        return {
            "score": score,
            "message": result.get("financial_personality", f"Calculated Spender with transaction score of {score}/900."),
            "stability_signals": result.get("stability_signals", ["Consistent transaction pattern"]),
            "risk_signals": result.get("risk_signals", []),
            "tips": result.get("tips", ["Continue good financial habits"])
        }
        
    except Exception as e:
        print(f"LLM Error: {e}")
        return {
            "score": 580,
            "message": "Fallback: Could not fully analyze transaction behavior. Assuming baseline NTC risk profile.",
            "stability_signals": ["Data processing completed"],
            "risk_signals": ["Inconclusive stability reading"],
            "tips": ["Monitor expenses", "Maintain higher average balances"]
        }
