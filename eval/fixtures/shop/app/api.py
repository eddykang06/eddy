from flask import Flask, abort, jsonify

from .db import users

app = Flask(__name__)


def get_user(user_id):
    user = users.get(user_id)
    if user is None:
        abort(404)
    return user


@app.get("/users/<int:user_id>")
def show_user(user_id):
    return jsonify(get_user(user_id))


@app.get("/users/<int:user_id>/orders")
def user_orders(user_id):
    return jsonify(get_user(user_id)["orders"])
