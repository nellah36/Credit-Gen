from faker import Faker
from datetime import datetime, timedelta
import random
import json

fake = Faker()

def generate_mock_transactions(phone_number: str, months: int = 8):
    """Generate realistic mock UPI + Bank transactions"""
    transactions = []
    start_date = datetime.now() - timedelta(days=months*30)
    
    categories = ["recharge", "rent", "groceries", "transport", "food", "shopping", "salary", "friends"]
    
    for i in range(180):  # ~6 months of activity
        date = start_date + timedelta(days=random.randint(0, months*30))
        amount = random.randint(50, 15000)
        
        if random.random() < 0.15:  # 15% salary credits
            amount = random.randint(8000, 45000)
            trans_type = "credit"
            category = "salary"
            desc = "Salary Credit"
        else:
            trans_type = "debit" if random.random() < 0.75 else "credit"
            category = random.choice(categories)
            desc = fake.sentence(nb_words=4)[:60]
        
        transactions.append({
            "date": date.strftime("%Y-%m-%d"),
            "amount": amount,
            "type": trans_type,
            "category": category,
            "description": desc,
            "upi_id": fake.email() if random.random() < 0.6 else None
        })
    
    # Sort by date
    transactions.sort(key=lambda x: x["date"])
    
    return {
        "phone_number": phone_number,
        "total_transactions": len(transactions),
        "summary": {
            "total_credits": sum(t["amount"] for t in transactions if t["type"] == "credit"),
            "total_debits": sum(t["amount"] for t in transactions if t["type"] == "debit"),
            "avg_monthly_balance": random.randint(4500, 28000)
        },
        "transactions": transactions[-120:]  # Last 120 transactions
    }
