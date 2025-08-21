from fastapi import FastAPI
from app.routes.orders import router as orders_router
from app.core.database import engine, Base
from app.services.kafka_consumer import start_consumer
from app.services.background_jobs import start_background_jobs
import threading

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Order Service")

app.include_router(orders_router, prefix="/api", tags=["orders"])


@app.on_event("startup")
async def startup_event() -> None:
    consumer_thread = threading.Thread(target=start_consumer, daemon=True)
    consumer_thread.start()
    start_background_jobs()


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Order Service is running!"}
