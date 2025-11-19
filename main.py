import os
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional

from database import create_document, get_documents, db
from schemas import Product

app = FastAPI(title="Gothic & Y2K Jewellery API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Gothic & Y2K Jewellery API running"}

@app.get("/test")
def test_database():
    response = {
        "backend": "✅ Running",
        "database": "❌ Not Available",
        "database_url": None,
        "database_name": None,
        "connection_status": "Not Connected",
        "collections": []
    }
    try:
        if db is not None:
            response["database"] = "✅ Available"
            response["database_url"] = "✅ Set" if os.getenv("DATABASE_URL") else "❌ Not Set"
            response["database_name"] = db.name if hasattr(db, 'name') else "✅ Connected"
            response["connection_status"] = "Connected"
            try:
                collections = db.list_collection_names()
                response["collections"] = collections[:10]
                response["database"] = "✅ Connected & Working"
            except Exception as e:
                response["database"] = f"⚠️  Connected but Error: {str(e)[:80]}"
        else:
            response["database"] = "⚠️  Available but not initialized"
    except Exception as e:
        response["database"] = f"❌ Error: {str(e)[:80]}"
    return response

# ------- Product Endpoints -------

class ProductCreate(BaseModel):
    title: str
    description: Optional[str] = None
    price: float
    category: str
    in_stock: bool = True
    image: Optional[str] = None

@app.get("/products", response_model=List[dict])
def list_products(category: Optional[str] = Query(None, description="Filter by category: gothic or y2k")):
    filter_dict = {}
    if category:
        filter_dict["category"] = category.lower()
    try:
        items = get_documents("product", filter_dict)
        # Convert ObjectId to string if present
        for item in items:
            if "_id" in item:
                item["id"] = str(item.pop("_id"))
        return items
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/products", status_code=201)
def create_product(payload: ProductCreate):
    try:
        # validate using Product schema fields superset
        product = Product(
            title=payload.title,
            description=payload.description,
            price=payload.price,
            category=payload.category.lower(),
            in_stock=payload.in_stock,
        )
        new_id = create_document("product", {**product.model_dump(), "image": payload.image})
        return {"id": new_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/seed", summary="Seed sample products for gothic and y2k collections")
def seed_products():
    try:
        existing = get_documents("product", {}, limit=1)
        if existing:
            return {"status": "already-seeded", "count": len(get_documents("product"))}
        samples = [
            {
                "title": "Raven Skull Ring",
                "description": "Oxidized sterling silver skull with raven engraving.",
                "price": 79.0,
                "category": "gothic",
                "in_stock": True,
                "image": "https://images.unsplash.com/photo-1606313564200-45a9f4f1a44d?q=80&w=1200&auto=format&fit=crop"
            },
            {
                "title": "Nightshade Cross Necklace",
                "description": "Blackened cross pendant with onyx stone.",
                "price": 65.0,
                "category": "gothic",
                "in_stock": True,
                "image": "https://images.unsplash.com/photo-1617038340249-ec9bf5dc50d0?q=80&w=1200&auto=format&fit=crop"
            },
            {
                "title": "Chrome Heart Choker",
                "description": "High-gloss chrome heart charm on leather choker.",
                "price": 49.0,
                "category": "y2k",
                "in_stock": True,
                "image": "https://images.unsplash.com/photo-1516726817505-f5ed825624d8?q=80&w=1200&auto=format&fit=crop"
            },
            {
                "title": "Bubble Star Earrings",
                "description": "Pastel acrylic stars with iridescent finish.",
                "price": 29.0,
                "category": "y2k",
                "in_stock": True,
                "image": "https://images.unsplash.com/photo-1606761568499-6d2451b23cbb?q=80&w=1200&auto=format&fit=crop"
            },
        ]
        for s in samples:
            create_document("product", s)
        return {"status": "seeded", "count": len(samples)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Schema endpoint (useful for admin tools)
@app.get("/schema")
def get_schema():
    return {
        "product": {
            "title": "str",
            "description": "str?",
            "price": "float",
            "category": "str",
            "in_stock": "bool",
            "image": "str?"
        }
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
