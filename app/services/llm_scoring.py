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
            "stability_signals": result.get("stability_signals", ["Consistent transaction pattern"]),
            "risk_signals": result.get("risk_signals", []),
            "tips": result.get("tips", ["Continue good financial habits"])
        }
        
    except Exception as e:
        print(f"LLM Error: {e}")
        # Fallback score
        return {
            "score": 620,
            "stability_signals": ["Mock data generated successfully"],
            "risk_signals": ["Limited transaction history"],
            "tips": ["Pay bills on time", "Maintain good balance", "Build consistent habits"]
        }
