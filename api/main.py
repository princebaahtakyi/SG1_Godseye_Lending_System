# SG1 FastAPI backend - main.py (FULL, UPDATED WITH AFRICA/ACCRA TIMEZONE)
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from decimal import Decimal, ROUND_HALF_UP
import psycopg2
from psycopg2.extras import RealDictCursor
import datetime
import pytz     # <<<<<< ADDED
import os

app = FastAPI(title="SG1 Lending API", version="1.0")

# ----------------------------------------------------------
# TIMEZONE SETUP (AFRICA / ACCRA)
# ----------------------------------------------------------
GHANA_TZ = pytz.timezone("Africa/Accra")

def now_gh():
    return datetime.datetime.now(GHANA_TZ)


# ----------------------------------------------------------
# DATABASE CONNECTION (Docker-friendly)
# ----------------------------------------------------------
def get_conn():
    return psycopg2.connect(
        dbname=os.getenv("POSTGRES_DB", "sg1db"),
        user=os.getenv("POSTGRES_USER", "sg1"),
        password=os.getenv("POSTGRES_PASSWORD", "sg1pass"),
        host=os.getenv("POSTGRES_HOST", "postgres"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
    )


# ----------------------------------------------------------
# Pydantic Models
# ----------------------------------------------------------
class BorrowerCreate(BaseModel):
    name: str
    phone: str
    email: str
    gender: str


class LoanCreate(BaseModel):
    borrower_id: int
    amount: Decimal
    term_months: int
    interest_rate: Decimal


class PaymentCreate(BaseModel):
    amount: Decimal


# ----------------------------------------------------------
# BORROWERS
# ----------------------------------------------------------
@app.post("/borrowers/")
def create_borrower(data: BorrowerCreate):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO core_borrower (name, phone, email, gender, created_at)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
    """, (data.name, data.phone, data.email, data.gender, now_gh()))
    borrower_id = cur.fetchone()[0]
    conn.commit()
    conn.close()
    return {"message": "Borrower created", "borrower_id": borrower_id}


@app.get("/borrowers/")
def list_borrowers():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, name, phone, email, gender, created_at
        FROM core_borrower
        ORDER BY id DESC
    """)
    rows = cur.fetchall()
    conn.close()
    borrowers = []
    for r in rows:
        borrowers.append({
            "id": r[0],
            "name": r[1],
            "phone": r[2],
            "email": r[3],
            "gender": r[4],
            "created_at": r[5]
        })
    return borrowers


@app.get("/borrowers/{borrower_id}")
def get_borrower(borrower_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, name, phone, email, gender, created_at
        FROM core_borrower WHERE id=%s
    """, (borrower_id,))
    r = cur.fetchone()
    conn.close()
    if not r:
        raise HTTPException(404, "Borrower not found")
    return {
        "id": r[0],
        "name": r[1],
        "phone": r[2],
        "email": r[3],
        "gender": r[4],
        "created_at": r[5]
    }


# ----------------------------------------------------------
# LOANS
# ----------------------------------------------------------
@app.post("/loans/")
def create_loan(data: LoanCreate):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO core_loan 
        (borrower_id, amount, term_months, interest_rate, status, created_at)
        VALUES (%s, %s, %s, %s, 'active', %s)
        RETURNING id
    """, (data.borrower_id, data.amount, data.term_months, data.interest_rate, now_gh()))
    loan_id = cur.fetchone()[0]
    conn.commit()
    conn.close()
    return {"message": "Loan created", "loan_id": loan_id}


@app.get("/loans/")
def list_loans():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            l.id,
            l.borrower_id,
            b.name AS borrower_name,
            l.amount,
            l.term_months,
            l.interest_rate,
            l.status,
            l.created_at
        FROM core_loan l
        JOIN core_borrower b ON b.id = l.borrower_id
        ORDER BY l.id DESC
    """)
    rows = cur.fetchall()
    conn.close()
    loans = []
    for r in rows:
        loans.append({
            "id": r[0],
            "borrower_id": r[1],
            "borrower": r[2],
            "amount": str(r[3]),
            "term_months": r[4],
            "interest_rate": str(r[5]),
            "status": r[6],
            "created_at": r[7]
        })
    return loans


@app.get("/loans/{loan_id}")
def get_loan_details(loan_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            l.id,
            l.borrower_id,
            b.name AS borrower_name,
            l.amount,
            l.term_months,
            l.interest_rate,
            l.status,
            l.created_at
        FROM core_loan l
        JOIN core_borrower b ON b.id = l.borrower_id
        WHERE l.id=%s
    """, (loan_id,))
    loan = cur.fetchone()
    conn.close()
    if not loan:
        raise HTTPException(404, "Loan not found")
    return {
        "loan_id": loan[0],
        "borrower_id": loan[1],
        "borrower": loan[2],
        "amount": str(loan[3]),
        "term_months": loan[4],
        "interest_rate": str(loan[5]),
        "status": loan[6],
        "created_at": loan[7]
    }


# ----------------------------------------------------------
# INSTALLMENTS
# ----------------------------------------------------------
@app.get("/loans/{loan_id}/installments/")
def list_installments(loan_id: int):
    conn = get_conn()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("""
        SELECT 
            id,
            installment_number,
            due_date,
            principal_component,
            interest_component,
            amount_due,
            balance_after,
            status,
            paid_amount,
            paid_at
        FROM core_repaymentinstallment
        WHERE loan_id = %s
        ORDER BY installment_number
    """, (loan_id,))
    rows = cur.fetchall()
    conn.close()

    installments = []
    for r in rows:
        installments.append({
            "id": r["id"],
            "installment_number": r["installment_number"],
            "due_date": r["due_date"],
            "principal_component": str(r["principal_component"]),
            "interest_component": str(r["interest_component"]),
            "amount_due": str(r["amount_due"]),
            "balance_after": str(r["balance_after"]),
            "status": r["status"],
            "paid_amount": str(r["paid_amount"] or "0"),
            "paid_at": r["paid_at"]
        })
    return {"loan_id": loan_id, "installments": installments}


# ----------------------------------------------------------
# PAYMENTS (LIST)
# ----------------------------------------------------------
@app.get("/payments/")
def list_payments():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            p.id,
            p.loan_id,
            l.borrower_id,
            b.name AS borrower_name,
            p.amount,
            p.paid_at
        FROM core_payment p
        JOIN core_loan l ON l.id = p.loan_id
        JOIN core_borrower b ON b.id = l.borrower_id
        ORDER BY p.id DESC
    """)
    rows = cur.fetchall()
    conn.close()

    payments = []
    for r in rows:
        payments.append({
            "id": r[0],
            "loan_id": r[1],
            "borrower_id": r[2],
            "borrower": r[3],
            "amount": str(r[4]),
            "paid_at": r[5]
        })
    return payments


# ----------------------------------------------------------
# SMART PAYMENT (FLAT-RATE ALLOCATION)
# ----------------------------------------------------------
@app.post("/loans/{loan_id}/pay")
def post_payment(loan_id: int, data: PaymentCreate):
    """
    Flat-rate FIFO installment allocation with optional overpayment.
    """
    amount = Decimal(data.amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be > 0")

    conn = get_conn()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)

        # 1) Create payment record
        cur.execute("""
            INSERT INTO core_payment (loan_id, amount, paid_at)
            VALUES (%s, %s, %s)
            RETURNING id, loan_id, amount, paid_at
        """, (loan_id, amount, now_gh()))
        payment_row = cur.fetchone()
        payment_id = payment_row["id"]

        remaining = amount
        allocations = []

        # 2) Get unpaid installments
        cur.execute("""
            SELECT id, installment_number, amount_due, COALESCE(paid_amount,0) as paid_amount
            FROM core_repaymentinstallment
            WHERE loan_id = %s 
              AND (COALESCE(amount_due,0) - COALESCE(paid_amount,0)) > 0
            ORDER BY installment_number
            FOR UPDATE
        """, (loan_id,))
        inst_rows = cur.fetchall()

        for inst in inst_rows:
            if remaining <= Decimal("0.00"):
                break

            inst_id = inst["id"]
            due = Decimal(str(inst["amount_due"]))
            paid_so_far = Decimal(str(inst["paid_amount"]))
            need = (due - paid_so_far)

            allocate = min(need, remaining).quantize(Decimal("0.01"))
            new_paid = (paid_so_far + allocate).quantize(Decimal("0.01"))

            new_status = "paid" if new_paid >= due else "partial"
            paid_at_val = now_gh() if new_paid >= due else None

            cur.execute("""
                UPDATE core_repaymentinstallment
                SET paid_amount = %s,
                    status = %s,
                    paid_at = COALESCE(%s, paid_at)
                WHERE id = %s
            """, (str(new_paid), new_status, paid_at_val, inst_id))

            allocations.append({
                "installment_id": inst_id,
                "installment_number": inst["installment_number"],
                "allocated": str(allocate),
                "remaining_for_installment": str((due - new_paid).quantize(Decimal("0.01")))
            })

            remaining -= allocate

        # 3) Overpayment
        overpayment = Decimal("0.00")
        if remaining > 0:
            overpayment = remaining

        conn.commit()

        return {
            "message": "Payment added and allocated",
            "payment_id": payment_id,
            "allocated_total": str(amount - overpayment),
            "overpayment": str(overpayment),
            "allocations": allocations
        }

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Allocation error: {e}")
    finally:
        conn.close()