"""Login / register routes. Accounts are not stored until a database is configured."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/auth", tags=["auth"])

_UNAVAILABLE = "User accounts are not configured"


class Creds(BaseModel):
  email: str
  password: str
  role: str = "user"  # "user" | "officer"


@router.post("/register")
def register(c: Creds):
  del c
  raise HTTPException(503, _UNAVAILABLE)


@router.post("/login")
def login(c: Creds):
  del c
  raise HTTPException(503, _UNAVAILABLE)
