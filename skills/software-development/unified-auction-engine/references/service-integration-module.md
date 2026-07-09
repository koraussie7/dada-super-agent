# Service Integration Module — Auto-Sync to Supplier Dashboard

> Created: 2026-05-18 | File: `app/routers/supplier_integration.py`

See `software-development/dada-ai-development` skill's `references/service-integration-module.md` for the full implementation.

## Quick Summary

Each service endpoint (hotel/food/massage) calls `sync_to_supplier()` after creating a request:

```python
try:
    from app.routers.supplier_integration import sync_to_supplier
    await sync_to_supplier(
        service_type="hotel",
        items={...},           # service-specific fields
        total_amount=float(req.max_budget or 0),
        note="호텔 요청: ...",
    )
except Exception as e:
    logger.warning(f"Supplier sync failed: {e}")
```

This creates a `supplier_orders` row in SQLite + broadcasts via WebSocket.
