import unittest, sqlite3
from core import Service,Error
from schema import statements

class Checks(unittest.TestCase):
    def setUp(self):
        db=sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("PRAGMA foreign_keys=ON")
        for sql in statements(False):
            db.execute(sql)
        self.s=Service(db)
        self.pw="Example9!"

    def status(self,code,fn,*args):
        with self.assertRaises(Error) as error:
            fn(*args)
        self.assertEqual(error.exception.status,code)

    def account(self,name="alex"):
        self.s.register(name,self.pw)
        return self.s.login(name,self.pw)

    def test_registration(self):
        self.assertEqual(self.s.me(self.account())["roles"],["user"])
        self.assertTrue(self.s.sql("SELECT password_hash FROM users").fetchone()[0].startswith("$argon2id$"))

    def test_duplicate(self):
        self.account()
        self.status(409,self.s.register,"alex",self.pw)

    def test_weak_password(self):
        for pw in ["short","Lowercase1","lowercase1!","UPPERCASE1!","Password!","Ab1!"]:
            self.status(422,self.s.register,"alex",pw)

    def test_login_rules(self):
        for name in ["ab","a"*33,"a b","имя"]:
            self.status(422,self.s.register,name,self.pw)
        for name in ["a_1","a"*32,"ab.cd-1"]:
            self.s.register(name,self.pw)

    def test_salt(self):
        self.account("one")
        self.account("two")
        self.assertEqual(self.s.sql("SELECT COUNT(DISTINCT password_hash) FROM users").fetchone()[0],2)

    def test_read(self):
        self.assertEqual(len(self.s.tickets(self.account())),3)

    def test_forbidden(self):
        t=self.account()
        self.status(403,self.s.close,t,1)
        self.status(403,self.s.grant,t,"alex","admin")
        self.assertEqual(self.s.tickets(t)[0]["state"],"open")

    def test_change_during_session(self):
        t=self.account()
        a=self.account("chief")
        self.s.sql("INSERT INTO user_roles SELECT id,'admin' FROM users WHERE login='chief'")
        self.s.grant(a,"alex","moderator")
        self.s.close(t,1)
        self.assertEqual(self.s.tickets(a)[0]["state"],"closed")
        self.status(403,self.s.grant,t,"alex","admin")
        self.assertEqual(self.s.me(a)["permissions"],["close","grant","read"])

    def test_logout(self):
        t=self.account()
        self.s.logout(t)
        self.status(401,self.s.me,t)
        self.status(401,self.s.login,"alex","incorrect")
