import sys
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from db import engine
from schema import ROLES

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__="users"
    id: Mapped[int]=mapped_column(primary_key=True)
    login: Mapped[str]

class UserRole(Base):
    __tablename__="user_roles"
    user_id: Mapped[int]=mapped_column(primary_key=True)
    role: Mapped[str]=mapped_column(primary_key=True)

if __name__=="__main__":
    login,role=sys.argv[1:]
    if role not in ROLES:
        sys.exit("Unknown role")
    with Session(engine) as session, session.begin():
        user=session.scalar(select(User).where(User.login==login))
        if not user:
            sys.exit("Register this login first")
        if not session.get(UserRole,(user.id,role)):
            session.add(UserRole(user_id=user.id,role=role))
    print(login,role)
