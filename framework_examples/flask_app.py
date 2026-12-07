from flask import Flask, jsonify

app = Flask(__name__)

DEVICES = [
    {"id": 1, "name": "Теплиця скло", "serial": "GH-01"},
    {"id": 2, "name": "Теплиця плівка", "serial": "GH-02"},
]


@app.get("/")
def index():
    return "<h1>Моніторинг обладнання: Теплиця розсади</h1>"


@app.get("/devices/<int:device_id>")
def device_detail(device_id: int):
    for item in DEVICES:
        if item["id"] == device_id:
            return jsonify(item)
    return jsonify({"error": "Not found"}), 404