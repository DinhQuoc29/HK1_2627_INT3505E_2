"""Week 10, exercise 2: authenticated posts CRUD with four protections.

The Week 6 folder contains the API specification but no runnable application,
so this implementation follows its /auth and /posts resource design.
"""

import hashlib
import hmac
import os
from functools import wraps

from flask import Flask, g, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from marshmallow import RAISE, Schema, ValidationError, fields, validate
from werkzeug.exceptions import RequestEntityTooLarge


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=1))

    class Meta:
        unknown = RAISE


class PostSchema(Schema):
    title = fields.String(required=True, validate=validate.Length(min=1, max=120))
    content = fields.String(required=True, validate=validate.Length(min=1, max=2000))

    class Meta:
        unknown = RAISE


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("APP_SECRET_KEY"),
        DEMO_EMAIL=os.getenv("DEMO_EMAIL"),
        DEMO_PASSWORD=os.getenv("DEMO_PASSWORD"),
        LOCAL_HTTP=os.getenv("LOCAL_HTTP") == "1",
        RATELIMIT_STORAGE_URI=os.getenv("RATELIMIT_STORAGE_URI", "memory://"),
        MAX_CONTENT_LENGTH=8192,
    )
    if config:
        app.config.update(config)
    if not all(app.config.get(key) for key in ("SECRET_KEY", "DEMO_EMAIL", "DEMO_PASSWORD")):
        raise RuntimeError("Set APP_SECRET_KEY, DEMO_EMAIL, and DEMO_PASSWORD before starting")

    Talisman(
        app,
        force_https=not app.config["LOCAL_HTTP"],
        content_security_policy={"default-src": "'none'", "frame-ancestors": "'none'"},
        frame_options="DENY",
        referrer_policy="no-referrer",
    )
    limiter = Limiter(
        get_remote_address,
        app=app,
        default_limits=["60 per minute"],
        storage_uri=app.config["RATELIMIT_STORAGE_URI"],
        headers_enabled=True,
    )

    access_signer = URLSafeTimedSerializer(
        app.config["SECRET_KEY"],
        salt="posts-access",
        signer_kwargs={"digest_method": hashlib.sha256},
    )
    posts = {}
    next_id = 1
    login_schema = LoginSchema()
    post_schema = PostSchema()

    def error(status, code, message, details=None):
        body = {"code": code, "message": message}
        if details is not None:
            body["details"] = details
        return jsonify(body), status

    def json_object():
        data = request.get_json(silent=True)
        if not request.is_json or not isinstance(data, dict):
            raise ValidationError({"body": ["Expected a JSON object."]})
        return data

    def validated_post(partial=False):
        data = post_schema.load(json_object(), partial=partial)
        if partial and not data:
            raise ValidationError({"body": ["At least one field is required."]})
        for key in ("title", "content"):
            if key in data:
                data[key] = data[key].strip()
                if not data[key]:
                    raise ValidationError({key: ["Must not be blank."]})
        return data

    def require_auth(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            scheme, separator, token = request.headers.get("Authorization", "").partition(" ")
            if not separator or scheme.lower() != "bearer" or not token:
                return error(401, "UNAUTHORIZED", "Bearer token required")
            try:
                claims = access_signer.loads(token, max_age=900)
            except (BadSignature, SignatureExpired):
                return error(401, "UNAUTHORIZED", "Invalid or expired token")
            if not isinstance(claims, dict) or claims.get("sub") != app.config["DEMO_EMAIL"]:
                return error(401, "UNAUTHORIZED", "Invalid or expired token")
            g.user_email = claims["sub"]
            return view(*args, **kwargs)

        return wrapped

    @app.errorhandler(ValidationError)
    def handle_validation(exc):
        return error(400, "VALIDATION_ERROR", "Invalid input", exc.messages)

    @app.errorhandler(RequestEntityTooLarge)
    def handle_large_body(_exc):
        return error(413, "PAYLOAD_TOO_LARGE", "Request body is too large")

    @app.errorhandler(429)
    def handle_rate_limit(_exc):
        return error(429, "RATE_LIMITED", "Too many requests")

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.post("/auth/login")
    @limiter.limit("3 per minute")
    def login():
        data = login_schema.load(json_object())
        valid_email = hmac.compare_digest(data["email"], app.config["DEMO_EMAIL"])
        valid_password = hmac.compare_digest(data["password"], app.config["DEMO_PASSWORD"])
        if not (valid_email and valid_password):
            return error(401, "INVALID_CREDENTIALS", "Invalid email or password")
        return jsonify(access_token=access_signer.dumps({"sub": data["email"]}), token_type="Bearer", expires_in=900)

    @app.get("/posts")
    @require_auth
    def list_posts():
        result = list(posts.values())
        return jsonify(data=result, total=len(result))

    @app.post("/posts")
    @require_auth
    def create_post():
        nonlocal next_id
        data = validated_post()
        post = {"id": next_id, "title": data["title"], "content": data["content"], "author": g.user_email}
        posts[next_id] = post
        next_id += 1
        return jsonify(post), 201, {"Location": f"/posts/{post['id']}"}

    @app.get("/posts/<int:post_id>")
    @require_auth
    def get_post(post_id):
        post = posts.get(post_id)
        return jsonify(post) if post else error(404, "NOT_FOUND", "Post not found")

    @app.put("/posts/<int:post_id>")
    @require_auth
    def replace_post(post_id):
        post = posts.get(post_id)
        if not post:
            return error(404, "NOT_FOUND", "Post not found")
        post.update(validated_post())
        return jsonify(post)

    @app.patch("/posts/<int:post_id>")
    @require_auth
    def update_post(post_id):
        post = posts.get(post_id)
        if not post:
            return error(404, "NOT_FOUND", "Post not found")
        post.update(validated_post(partial=True))
        return jsonify(post)

    @app.delete("/posts/<int:post_id>")
    @require_auth
    def delete_post(post_id):
        if post_id not in posts:
            return error(404, "NOT_FOUND", "Post not found")
        del posts[post_id]
        return "", 204

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5001, debug=False)
