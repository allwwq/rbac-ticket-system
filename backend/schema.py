ROLES = {"user": ["read"], "moderator": ["read", "close"], "admin": ["read", "close", "grant"]}
TABLES = ["users","roles","permissions","user_roles","role_permissions","tickets","sessions"]

def statements(postgres):
    pk = "SERIAL PRIMARY KEY" if postgres else "INTEGER PRIMARY KEY"
    yield f"""CREATE TABLE users(id {pk}, login VARCHAR(32) NOT NULL UNIQUE,
              password_hash TEXT NOT NULL, created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)"""
    yield "CREATE TABLE roles(name TEXT PRIMARY KEY)"
    yield "CREATE TABLE permissions(name TEXT PRIMARY KEY)"
    yield """CREATE TABLE user_roles(user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
             role TEXT REFERENCES roles(name), PRIMARY KEY(user_id,role))"""
    yield """CREATE TABLE role_permissions(role TEXT REFERENCES roles(name),
             permission TEXT REFERENCES permissions(name), PRIMARY KEY(role,permission))"""
    yield f"CREATE TABLE tickets(id {pk}, title TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'open')"
    yield """CREATE TABLE sessions(digest TEXT PRIMARY KEY, user_id INTEGER NOT NULL
             REFERENCES users(id) ON DELETE CASCADE, expires BIGINT NOT NULL)"""
    for perm in sorted(set().union(*ROLES.values())):
        yield f"INSERT INTO permissions VALUES ('{perm}')"
    for role, perms in ROLES.items():
        yield f"INSERT INTO roles VALUES ('{role}')"
        for perm in perms:
            yield f"INSERT INTO role_permissions VALUES ('{role}','{perm}')"
    for title in ["Доступ к корпоративному VPN","Проверка резервной копии","Обновление сертификата"]:
        yield f"INSERT INTO tickets(title) VALUES ('{title}')"
