from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from .common import find_device, list_devices

app = FastAPI(title="Monitoring API — Variant 02")


class DeviceResponse(BaseModel):
    id: int
    name: str
    serial: str


@app.get("/devices", response_model=list[DeviceResponse])
def devices_list():
    return list_devices()


@app.get("/devices/{device_id}", response_model=DeviceResponse)
def device_detail(device_id: int):
    device = find_device(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Пристрій не знайдено")
    return device