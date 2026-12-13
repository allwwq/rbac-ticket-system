import os, re, secrets, time, hmac, json, logging
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
from cryptography.exceptions import InvalidKey
from schema import ROLES

log = logging.getLogger("tickets")
log.setLevel(logging.INFO)
log.propagate = False
log.addHandler(logging.StreamHandler())
env = os.environ
if env.get("HASH_SCHEME","argon2id") != "argon2id":
    raise ValueError("Нужен argon2id")
key = env["SECRET_KEY"].encode() if env.get("SECRET_KEY") else secrets.token_bytes(32)

def audit(event, status):
    log.log(logging.ERROR if status >= 400 else logging.INFO, json.dumps({
        "level":"ERROR" if status >= 400 else "INFO", "event":event, "status":status,
        "ts":int(time.time()), "env":env.get("APP_ENV","local")}))

def hash_password(password):
    return Argon2id(salt=secrets.token_bytes(16), length=32,
        iterations=int(env.get("ARGON2_TIME_COST","3")),
        memory_cost=int(env.get("ARGON2_MEMORY_COST","65536")),
        lanes=int(env.get("ARGON2_PARALLELISM","2"))).derive_phc_encoded(password.encode())

class Error(Exception):
    def __init__(self,status,message,event="validation"):
        self.status, self.message = status, message
        audit(event,status)

def digest(token):
    return hmac.digest(key,token.encode(),"sha256").hex()

class Service:
    def __init__(self,conn,pg=False):
        self.conn,self.pg = conn,pg

    def sql(self,statement,*params):
        cur = self.conn.cursor()
        cur.execute(statement.replace("?","%s") if self.pg else statement,params)
        return cur

    def register(self,login,password):
        if not re.fullmatch(r"[a-zA-Z0-9._-]{3,32}",login):
            raise Error(422,"Логин должен содержать 3–32 символа из A–Z, a–z, 0–9, точки, дефиса и подчёркивания.")
        if not (8 <= len(password) <= 256 and any(map(str.isupper,password))
                and any(map(str.islower,password)) and any(map(str.isdigit,password))
                and any(not c.isalnum() and not c.isspace() for c in password)):
            raise Error(422,"Нужны 8–256 символов, заглавная и строчная буквы, цифра и спецсимвол.")
        row = self.sql("""INSERT INTO users(login,password_hash) VALUES (?,?)
            ON CONFLICT(login) DO NOTHING RETURNING id""",login,hash_password(password)).fetchone()
        if not row:
            raise Error(409,"Этот логин уже занят.","duplicate")
        self.sql("INSERT INTO user_roles VALUES (?, 'user')",row[0])
        self.conn.commit()
        audit("registered",201)
        return {"message":"Пользователь создан. Войдите в систему."}

    def login(self,login,password):
        row = self.sql("SELECT id,password_hash FROM users WHERE login=?",login).fetchone()
        try:
            if not row:
                raise InvalidKey
            Argon2id.verify_phc_encoded(password.encode(),row[1])
        except InvalidKey:
            raise Error(401,"Неверный логин или пароль.","login_failed")
        token = secrets.token_urlsafe(32)
        self.sql("DELETE FROM sessions WHERE expires<=?",int(time.time()))
        self.sql("INSERT INTO sessions VALUES (?,?,?)",digest(token),row[0],int(time.time())+3600)
        self.conn.commit()
        return token

    def logout(self,token):
        self.sql("DELETE FROM sessions WHERE digest=?",digest(token))
        self.conn.commit()
        return {"message":"Сеанс завершён."}

    def me(self,token,required=None):
        row = self.sql("""SELECT u.id,u.login FROM users u JOIN sessions s ON u.id=s.user_id
            WHERE s.digest=? AND s.expires>?""",digest(token),int(time.time())).fetchone()
        if not row:
            raise Error(401,"Войдите в систему.","unauthenticated")
        pairs = self.sql("""SELECT ur.role,rp.permission FROM user_roles ur
            JOIN role_permissions rp ON ur.role=rp.role WHERE ur.user_id=?""",row[0]).fetchall()
        rights = sorted({p for r,p in pairs})
        if required and required not in rights:
            raise Error(403,"Недостаточно прав.","forbidden")
        return dict(login=row[1],roles=sorted({r for r,p in pairs}),permissions=rights)

    def tickets(self,token):
        self.me(token,"read")
        return [dict(id=i,title=t,state=s) for i,t,s in self.sql("SELECT id,title,state FROM tickets ORDER BY id").fetchall()]

    def close(self,token,number):
        self.me(token,"close")
        if not self.sql("UPDATE tickets SET state='closed' WHERE id=? RETURNING id",number).fetchone():
            raise Error(404,"Заявка не найдена.","missing")
        self.conn.commit()
        return {"message":f"Заявка №{number} закрыта."}

    def grant(self,token,login,role):
        self.me(token,"grant")
        if role not in ROLES:
            raise Error(422,"Неизвестная роль.")
        row = self.sql("SELECT id FROM users WHERE login=?",login).fetchone()
        if not row:
            raise Error(404,"Пользователь не найден.","missing")
        self.sql("INSERT INTO user_roles VALUES (?,?) ON CONFLICT DO NOTHING",row[0],role)
        self.conn.commit()
        audit("role_granted",200)
        return {"message":f"У {login} есть роль {role}."}
