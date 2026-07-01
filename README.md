# Minibib — Distributed Bookstore with gRPC

A distributed, two-tier bookstore system built with gRPC. Three independent servers communicate via Remote Procedure Calls defined in a shared Protobuf schema; a Python client talks only to the front-end, unaware of the back-end topology.

Built as a Distributed Systems course project.

## Architecture

```
  Client (cliente.py)
       │
       │ gRPC (Search / Lookup / Buy)
       ▼
  Front-End Server (frontend_server.py)   :50053
       │                    │
       │ Query/BuyAtomic    │ Buy
       ▼                    ▼
  Catalog Server       Orders Server
  (catalogo_server.py) (pedidos_server.py)
        :50051               :50052
                  │
                  │ BuyAtomic
                  ▼
            Catalog Server
```

- **Front-End** — single entry point for clients. Routes `search`/`lookup` to the Catalog and `buy` to the Orders server.
- **Catalog Server** — holds the in-memory inventory. Owns all stock mutation logic.
- **Orders Server** — processes purchase requests by delegating to the Catalog's atomic buy operation.

## Implemented operations

| Client call | Front-End | Back-end |
|---|---|---|
| `search(topic)` | → Catalog `Query(topic)` | returns matching item numbers |
| `lookup(item_number)` | → Catalog `Query(item_number)` | returns name, topic, stock |
| `buy(item_number)` | → Orders `Buy` | → Catalog `BuyAtomic` |

## Concurrency and the race condition fix

The original naive implementation of `Buy` in the Orders server made two separate RPC calls to the Catalog:

```python
# UNSAFE — race condition
stock = catalogo.Query(item_number).stock   # RPC 1: read
if stock > 0:
    catalogo.Update(item_number, qty=-1)    # RPC 2: write
```

Two concurrent buyers could both read `stock = 1`, both pass the check, and both decrement — selling the same last copy twice.

The fix consolidates both operations into a single `BuyAtomic` RPC on the Catalog server, which holds `threading.Lock` for the entire check-and-decrement:

```python
# SAFE — atomic under a single lock
def BuyAtomic(self, request, context):
    with self.lock:
        if book['stock'] <= 0:
            return BuyResponse(success=False, message="Out of stock")
        book['stock'] -= 1
        return BuyResponse(success=True, message="Purchase successful")
```

The lock is released only after the decrement, so no two buyers can interleave between the check and the write.

## Design decisions

- **All stock mutation lives in the Catalog server**: the Orders server contains no business logic — it delegates entirely to `BuyAtomic`. This keeps the concurrency boundary in one place and makes the system easier to reason about.
- **In-memory catalog**: no persistence layer was required by the spec. A restart resets stock — acceptable for a course project, and explicitly listed as a known limitation.
- **Protobuf schema as the contract**: all three servers and the client are generated from the same `minibib.proto`, so the interface is the single source of truth and any breaking change is caught at code-generation time rather than at runtime.

## Running it

**Install dependencies:**
```bash
pip install grpcio grpcio-tools
```

**Regenerate gRPC stubs (only needed if you edit `minibib.proto`):**
```bash
python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. minibib.proto
```

**Start all servers (four separate terminals):**
```bash
# Terminal 1 — Catalog
python catalogo_server.py

# Terminal 2 — Orders (needs Catalog address)
python pedidos_server.py localhost:50051

# Terminal 3 — Front-End (needs Catalog and Orders addresses)
python frontend_server.py localhost:50051 localhost:50052

# Terminal 4 — Client (needs Front-End address)
python cliente.py localhost:50053
```

## Known limitations

- Catalog state is in-memory only — restarting the Catalog server resets all stock.
- No authentication or TLS; intended for local/trusted network use only.
- The Orders server has no retry logic; a transient Catalog failure returns an error to the client immediately.

## Project structure

```
minibib.proto          Protobuf service and message definitions (source of truth)
catalogo_server.py     In-memory inventory; owns all stock mutation including BuyAtomic
pedidos_server.py      Purchase request handler; delegates to Catalog's BuyAtomic
frontend_server.py     Client-facing entry point; routes to Catalog and Orders
cliente.py             CLI client
minibib_pb2.py         Generated Protobuf message classes (do not edit)
minibib_pb2_grpc.py    Generated gRPC stubs (do not edit)
```
