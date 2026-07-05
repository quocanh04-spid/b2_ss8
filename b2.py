from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from typing import List
import re

app = FastAPI(title="IT Asset Management API")

assets = [
    {
        "id": 1,
        "serial_number": "SN-MAC-01",
        "model": "MacBook Pro M3",
        "stock_available": 5,
        "status": "READY"
    },
    {
        "id": 2,
        "serial_number": "SN-DELL-02",
        "model": "Dell UltraSharp 27",
        "stock_available": 10,
        "status": "READY"
    },
    {
        "id": 3,
        "serial_number": "SN-THINK-03",
        "model": "ThinkPad X1 Carbon",
        "stock_available": 0,
        "status": "REPAIRING"
    }
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]

STATUS = ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]


class Asset(BaseModel):
    serial_number: str
    model: str = Field(min_length=2, max_length=255)
    stock_available: int = Field(ge=0)
    status: str

    @field_validator("status")
    @classmethod
    def check_status(cls, v):
        if v not in STATUS:
            raise ValueError("Invalid status")
        return v


class Allocation(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(gt=0)
    start_date: str
    duration_months: int = Field(ge=1, le=12)

    @field_validator("employee_email")
    @classmethod
    def validate_email(cls, v):
        pattern = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'
        if not re.match(pattern, v):
            raise ValueError("Invalid email format")
        return v


@app.get("/")
def home():
    return {"message": "IT Asset Management API"}


@app.post("/assets")
def create_asset(asset: Asset):

    for a in assets:
        if a["serial_number"] == asset.serial_number:
            raise HTTPException(
                status_code=400,
                detail="Serial number already exists"
            )

    new_asset = asset.model_dump()

    new_asset["id"] = len(assets) + 1

    assets.append(new_asset)

    return new_asset


@app.get("/assets")
def get_assets(
        keyword: str = None,
        status: str = None,
        min_stock: int = None
):

    result = assets

    if keyword:
        keyword = keyword.lower()

        result = [
            a for a in result
            if keyword in a["serial_number"].lower()
            or keyword in a["model"].lower()
        ]

    if status:
        result = [
            a for a in result
            if a["status"] == status
        ]

    if min_stock is not None:
        result = [
            a for a in result
            if a["stock_available"] >= min_stock
        ]

    return result


@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):

    for asset in assets:
        if asset["id"] == asset_id:
            return asset

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, asset: Asset):

    for i in range(len(assets)):

        if assets[i]["id"] == asset_id:

            for other in assets:
                if (
                        other["id"] != asset_id
                        and other["serial_number"] == asset.serial_number
                ):
                    raise HTTPException(
                        status_code=400,
                        detail="Serial number already exists"
                    )

            new_asset = asset.model_dump()

            new_asset["id"] = asset_id

            assets[i] = new_asset

            return new_asset

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):

    for i in range(len(assets)):
        if assets[i]["id"] == asset_id:
            deleted = assets.pop(i)
            return {
                "message": "Deleted successfully",
                "asset": deleted
            }

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.post("/allocations")
def create_allocation(allocation: Allocation):

    asset = None

    for a in assets:
        if a["id"] == allocation.asset_id:
            asset = a
            break

    if asset is None:
        raise HTTPException(
            status_code=404,
            detail="Asset not found"
        )

    if asset["status"] != "READY":
        raise HTTPException(
            status_code=400,
            detail="Asset is not READY"
        )

    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(
            status_code=400,
            detail="Insufficient stock"
        )

    asset["stock_available"] -= allocation.allocated_quantity

    if asset["stock_available"] == 0:
        asset["status"] = "ALLOCATED"

    new_allocation = allocation.model_dump()

    new_allocation["id"] = len(allocations) + 1

    allocations.append(new_allocation)

    return new_allocation


@app.get("/allocations")
def get_allocations():
    return allocations