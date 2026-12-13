import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from main import app
from db import service
from core import Service
from schema import statements

@pytest.fixture
def client():
    engine=create_engine("sqlite://",poolclass=StaticPool,connect_args={"check_same_thread":False})
    conn=engine.raw_connection()
    s=Service(conn)
    for statement in statements(False):
        s.sql(statement)
    conn.commit()
    app.dependency_overrides[service]=lambda:s
    try:
        with TestClient(app) as c:
            yield c,s
    finally:
        app.dependency_overrides.clear()
        conn.close()
        engine.dispose()

data={"login":"alex","password":"Example9!"}

def auth(c):
    assert c.post("/api/register",json=data).status_code==201
    return {"Authorization":"Bearer "+c.post("/api/login",json=data).json()["token"]}

def test_register(client):
    c,s=client
    assert c.post("/api/register",json=data).status_code==201
    assert s.sql("SELECT password_hash FROM users").fetchone()[0].startswith("$argon2id$")

def test_duplicate(client):
    c,s=client
    auth(c)
    assert c.post("/api/register",json=data).status_code==409

def test_invalid(client):
    c,s=client
    for body in [dict(data,password="weak"),dict(data,role="admin"),dict(data,login="ab")]:
        result=c.post("/api/register",json=body)
        assert result.status_code==422 and body["password"] not in result.text

def test_allowed(client):
    c,s=client
    headers=auth(c)
    assert c.get("/api/tickets",headers=headers).status_code==200
    s.sql("INSERT INTO user_roles VALUES (1,'moderator')")
    s.conn.commit()
    assert c.post("/api/tickets/1/close",headers=headers).status_code==200

def test_denied(client):
    c,s=client
    assert c.get("/api/tickets").status_code==401
    headers=auth(c)
    assert c.post("/api/tickets/1/close",headers=headers).status_code==403
    assert c.post("/api/roles",headers=headers,json={"login":"alex","role":"admin"}).status_code==403
