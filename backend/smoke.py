import secrets, httpx
from db import engine
from sqlalchemy import text
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

def run():
    prefix="test_"+secrets.token_hex(5)
    password=secrets.token_urlsafe(15)+"Ww7!"
    account={"login":prefix,"password":password}
    chief=dict(account,login=prefix+"_a")
    with httpx.Client(base_url="http://frontend/api/",timeout=15) as c:
        def post(path,status,data=None,headers=None):
            r=c.post(path,json=data,headers=headers)
            assert r.status_code==status,(path,r.status_code)
            print(path,status)
            return r.json()
        post("register",201,account)
        post("register",409,account)
        post("register",422,dict(account,password="weak"))
        post("register",201,chief)
        with engine.begin() as conn:
            stored=conn.scalar(text("SELECT password_hash FROM users WHERE login=:login"),{"login":prefix})
            Argon2id.verify_phc_encoded(password.encode(),stored)
            conn.execute(text("INSERT INTO user_roles SELECT id,'admin' FROM users WHERE login=:login"),{"login":chief["login"]})
            ticket=conn.scalar(text("INSERT INTO tickets(title) VALUES ('Smoke test') RETURNING id"))
        def auth(data):
            return {"Authorization":"Bearer "+post("login",200,data)["token"]}
        user,admin=auth(account),auth(chief)
        try:
            path=f"tickets/{ticket}/close"
            post(path,403,headers=user)
            post("roles",200,{"login":prefix,"role":"moderator"},admin)
            post(path,200,headers=user)
            assert any(t["id"]==ticket and t["state"]=="closed" for t in c.get("tickets",headers=user).json())
        finally:
            with engine.begin() as conn:
                conn.execute(text("DELETE FROM tickets WHERE id=:id"),{"id":ticket})
                conn.execute(text("DELETE FROM users WHERE login IN (:a,:b)"),{"a":prefix,"b":chief["login"]})
    print("OK")

if __name__=="__main__":
    run()
