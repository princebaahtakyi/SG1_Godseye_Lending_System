
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
import math

app = FastAPI(title='ApexLend Backend API')

class AmortizeRequest(BaseModel):
    amount: float
    term: int
    rate: float

@app.post('/amortize')
def amortize(req: AmortizeRequest):
    # simple equal payment amortization
    P = req.amount
    r = req.rate
    n = req.term
    if r == 0:
        payment = P / n
    else:
        monthly_r = r
        payment = P * (monthly_r * (1+monthly_r)**n) / ((1+monthly_r)**n - 1)
    schedule = []
    balance = P
    for i in range(1, n+1):
        interest = balance * monthly_r
        principal = payment - interest
        balance -= principal
        schedule.append({'period': i, 'payment': round(payment,2), 'principal': round(principal,2), 'interest': round(interest,2), 'balance': round(max(balance,0),2)})
    return {'payment': round(payment,2), 'schedule': schedule}
