import json
import urllib.request
import urllib.error
import psycopg

API = "http://localhost:8003"
EMAIL = "marcos.lobo@mcap.com.br"
PWD1 = "HistSenhaA@2026"
PWD2 = "HistSenhaB@2026"
DSN = "postgresql://postgres:postgres@localhost:5432/esocial_collector"


def post(path: str, payload: dict):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{API}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        try:
            parsed = json.loads(body)
        except Exception:
            parsed = {"detail": body}
        return e.code, parsed


def set_old_used_at():
    with psycopg.connect(DSN) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE auth_activation_tokens t
                   SET used_at = NOW() - INTERVAL '16 minutes'
                  FROM users_tenant u
                 WHERE t.user_id = u.id
                   AND lower(u.corporate_email) = lower(%s)
                   AND t.token_type = 'PASSWORD_RESET'
                   AND t.status = 'USADO'
                   AND t.used_at IS NOT NULL
                """,
                (EMAIL,),
            )
        conn.commit()


set_old_used_at()

s, r = post("/api/auth/esqueci-senha", {"corporate_email": EMAIL})
assert s == 200, (s, r)
t1 = r["debug_token"]
s, r = post("/api/auth/redefinir-senha", {"token_plain": t1, "new_password": PWD1})
print("STEP1", s, r.get("message", r.get("detail")))
assert s == 200, (s, r)

set_old_used_at()

s, r = post("/api/auth/esqueci-senha", {"corporate_email": EMAIL})
assert s == 200, (s, r)
t2 = r["debug_token"]
s, r = post("/api/auth/redefinir-senha", {"token_plain": t2, "new_password": PWD2})
print("STEP2", s, r.get("message", r.get("detail")))
assert s == 200, (s, r)

set_old_used_at()

s, r = post("/api/auth/esqueci-senha", {"corporate_email": EMAIL})
assert s == 200, (s, r)
t3 = r["debug_token"]
s, r = post("/api/auth/redefinir-senha", {"token_plain": t3, "new_password": PWD1})
print("REUSE", s, r.get("detail"))
