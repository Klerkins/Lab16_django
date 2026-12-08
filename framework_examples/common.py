DEVICES = [
    {"id": 1, "name": "Теплиця скло", "serial": "GH-01"},
    {"id": 2, "name": "Теплиця плівка", "serial": "GH-02"},
]


def list_devices() -> list[dict]:
    return [item.copy() for item in DEVICES]


def find_device(device_id: int) -> dict | None:
    for item in DEVICES:
        if item["id"] == device_id:
            return item.copy()
    return None