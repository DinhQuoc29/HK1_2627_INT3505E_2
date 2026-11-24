"""Demo API endpoint protected by the Sunset decorator."""

from datetime import datetime, timezone

from flask import Flask

if __package__:
    from .sunset import deprecate_at
else:
    from sunset import deprecate_at


app = Flask(__name__)
app.json.sort_keys = False

V1_SUNSET = datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
USER = {
    "first_name": "Nguyễn",
    "last_name": "Văn A",
    "email": "a@vnu.vn",
}


@app.get("/api/v1/users/<int:uid>")
@deprecate_at(V1_SUNSET, replacement="/api/v2/users")
def get_user_v1(uid):
    return {
        "id": uid,
        "full_name": f'{USER["first_name"]} {USER["last_name"]}',
    }


@app.get("/api/v2/users/<int:uid>")
def get_user_v2(uid):
    return {
        "id": uid,
        "first_name": USER["first_name"],
        "last_name": USER["last_name"],
        "email": USER["email"],
    }


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
