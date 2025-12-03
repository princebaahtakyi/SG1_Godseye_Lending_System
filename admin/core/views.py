# admin/core/views.py
import json
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.utils import timezone
from decimal import Decimal
from .models import Borrower, Loan

@csrf_exempt
def create_loan(request):
    """
    POST JSON:
    {
      "borrower": {"name": "...", "phone": "...", "email": "...", "gender": "..."},
      "loan": {"amount": "1000.00", "term_months": 3, "interest_rate": "5.00"}
    }
    Response: { "loan_id": <id>, "borrower_id": <id> }
    """
    if request.method != "POST":
        return JsonResponse({"error": "method_not_allowed"}, status=405)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"error": "invalid_json"}, status=400)

    borrower_data = payload.get("borrower", {})
    loan_data = payload.get("loan", {})

    # Validate required fields
    if not borrower_data.get("phone") or not borrower_data.get("name"):
        return JsonResponse({"error": "borrower name and phone required"}, status=400)
    if not loan_data.get("amount") or not loan_data.get("term_months") or loan_data.get("interest_rate") is None:
        return JsonResponse({"error": "loan amount, term_months and interest_rate required"}, status=400)

    # Create or get borrower by unique phone
    borrower, created = Borrower.objects.get_or_create(
        phone=borrower_data["phone"],
        defaults={
            "name": borrower_data.get("name", "Unknown"),
            "email": borrower_data.get("email", ""),
            "gender": borrower_data.get("gender", ""),
        },
    )

    # Create loan (use Decimal for amount/interest)
    try:
        amount = Decimal(str(loan_data["amount"]))
    except Exception:
        return JsonResponse({"error": "invalid_amount"}, status=400)

    try:
        term_months = int(loan_data["term_months"])
    except Exception:
        return JsonResponse({"error": "invalid_term_months"}, status=400)

    try:
        interest_rate = Decimal(str(loan_data["interest_rate"]))
    except Exception:
        return JsonResponse({"error": "invalid_interest_rate"}, status=400)

    loan = Loan.objects.create(
        borrower=borrower,
        amount=amount,
        term_months=term_months,
        interest_rate=interest_rate,
    )

    # Django signals will create installments automatically (your signal handler)
    return JsonResponse({"loan_id": loan.id, "borrower_id": borrower.id}, status=201)