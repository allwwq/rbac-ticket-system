from fastapi import FastAPI, Depends, Header
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, SecretStr
from db import service
from core import Error, audit

app = FastAPI(title="Журнал заявок · RBAC",debug=False)

class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    login: str
    password: SecretStr

class Grant(BaseModel):
    login: str
    role: str

@app.exception_handler(Error)
async def failed(request,exc):
    return JSONResponse({"message":exc.message},status_code=exc.status)

@app.exception_handler(RequestValidationError)
async def invalid(request,exc):
    audit("validation",422)
    return JSONResponse({"message":"Проверьте поля запроса."},status_code=422)

def token(authorization: str = Header(default="")):
    return authorization[7:] if authorization.startswith("Bearer ") else ""

@app.post("/api/register",status_code=201)
def register(data: Credentials,s=Depends(service)):
    return s.register(data.login,data.password.get_secret_value())

@app.post("/api/login")
def login(data: Credentials,s=Depends(service)):
    return {"token":s.login(data.login,data.password.get_secret_value())}

@app.post("/api/logout")
def logout(t=Depends(token),s=Depends(service)):
    return s.logout(t)

@app.get("/api/me")
def me(t=Depends(token),s=Depends(service)):
    return s.me(t)

@app.get("/api/tickets")
def tickets(t=Depends(token),s=Depends(service)):
    return s.tickets(t)

@app.post("/api/tickets/{number}/close")
def close(number:int,t=Depends(token),s=Depends(service)):
    return s.close(t,number)

@app.post("/api/roles")
def grant(data:Grant,t=Depends(token),s=Depends(service)):
    return s.grant(t,data.login,data.role)
