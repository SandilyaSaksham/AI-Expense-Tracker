"""SQL layer: SQLite by default, Postgres in production (set DATABASE_URL)."""
import os
from datetime import date
import pandas as pd
from sqlalchemy import (create_engine, text, MetaData, Table, Column,
                        Integer, Float, String, Date)


def _db_url():
    try:
        import streamlit as st
        if "DATABASE_URL" in st.secrets:
            return st.secrets["DATABASE_URL"]
    except Exception:
        pass
    return os.getenv("DATABASE_URL", "sqlite:///expenses.db")


engine = create_engine(_db_url(), pool_pre_ping=True)
meta = MetaData()
expenses = Table(
    "expenses", meta,
    Column("id", Integer, primary_key=True),
    Column("date", Date, nullable=False),
    Column("amount", Float, nullable=False),
    Column("category", String(50)),
    Column("description", String(255)),
)
meta.create_all(engine)


def add_expense(d: date, amount: float, category: str, description: str):
    with engine.begin() as c:
        c.execute(expenses.insert().values(
            date=d, amount=amount, category=category, description=description))


def delete_expense(expense_id: int):
    with engine.begin() as c:
        c.execute(expenses.delete().where(expenses.c.id == expense_id))


def get_all() -> pd.DataFrame:
    return pd.read_sql(
        text("SELECT * FROM expenses ORDER BY date DESC, id DESC"),
        engine, parse_dates=["date"])


def category_summary(start: date, end: date) -> pd.DataFrame:
    q = text("""SELECT category, SUM(amount) AS total, COUNT(*) AS n
                FROM expenses WHERE date >= :s AND date < :e
                GROUP BY category ORDER BY total DESC""")
    return pd.read_sql(q, engine, params={"s": start, "e": end})


def daily_summary(start: date, end: date) -> pd.DataFrame:
    q = text("""SELECT date, SUM(amount) AS total FROM expenses
                WHERE date >= :s AND date < :e GROUP BY date ORDER BY date""")
    return pd.read_sql(q, engine, params={"s": start, "e": end}, parse_dates=["date"])
