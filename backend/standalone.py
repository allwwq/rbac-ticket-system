from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import sqlite3,json,secrets,re
from core import Service,Error
from schema import statements

base=Path(__file__).resolve().parent.parent/"frontend"
db=sqlite3.connect(":memory:")
for sql in statements(False):
    db.execute(sql)
s=Service(db)
pw=secrets.token_urlsafe(12)+"Qq1!"
for login,role in [("chief","admin"),("reviewer","moderator")]:
    s.register(login,pw)
    s.sql("INSERT INTO user_roles SELECT id,? FROM users WHERE login=?",role,login)
db.commit()
print("Temporary password for chief and reviewer:",pw,flush=True)

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,data,mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.end_headers()
        self.wfile.write((json.dumps(data) if mime=="application/json" else data).encode())

    def do_GET(self):
        if self.path in ["/","/register","/login","/main.js","/style.css","/ui.js"]:
            name={"/main.js":"standalone.js","/style.css":"style.css","/ui.js":"ui.js"}.get(self.path,"index.html")
            return self.reply(200,(base/name).read_text(encoding="utf8"),{"js":"text/javascript","css":"text/css","html":"text/html"}[name.split(".")[-1]])
        self.route()

    def do_POST(self):
        self.route()

    def route(self):
        try:
            t=self.headers.get("Authorization","").removeprefix("Bearer ")
            data=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
            path=self.path
            if self.command=="GET":
                if path=="/api/me": return self.reply(200,s.me(t))
                if path=="/api/tickets": return self.reply(200,s.tickets(t))
            else:
                if path=="/api/register": return self.reply(201,s.register(**data))
                if path=="/api/login": return self.reply(200,{"token":s.login(**data)})
                if path=="/api/logout": return self.reply(200,s.logout(t))
                if path=="/api/roles": return self.reply(200,s.grant(t,**data))
                m=re.fullmatch(r"/api/tickets/(\d+)/close",path)
                if m:return self.reply(200,s.close(t,int(m[1])))
            self.reply(404,{"message":"Не найдено"})
        except Error as e:
            db.rollback()
            self.reply(e.status,{"message":e.message})
        except (TypeError,ValueError,AttributeError):
            db.rollback()
            self.reply(422,{"message":"Проверьте поля запроса."})

if __name__=="__main__":
    HTTPServer(("127.0.0.1",8765),Handler).serve_forever()
