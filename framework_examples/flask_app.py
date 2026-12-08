from flask import Flask, jsonify
from .common import find_device, list_devices

app = Flask(__name__)


@app.get("/")
def index():
    return "<h1>Моніторинг обладнання: Теплиця розсади</h1>"


@app.get("/devices")
def devices_list():
    return jsonify(list_devices())


@app.get("/devices/<int:device_id>")
def device_detail(device_id: int):
    device = find_device(device_id)
    if device is None:
        return jsonify({"error": "Not found"}), 404
    return jsonify(device)