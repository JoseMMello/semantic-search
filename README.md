# Semantic Search POC for Meat E-commerce

AI-powered semantic search for a meat e-commerce, focused on understanding what the customer wants to cook instead of depending only on exact product names.

The goal is to turn a search box into an intention-based shopping assistant.

## What Problem This Solves

In a meat e-commerce, customers often do not know the exact cut they need.

They may not search for `acem`, `musculo`, `paleta`, or `peito`.

Instead, they usually search by cooking intention:

- `barbecue for 10 people`
- `chicken stroganoff for 5 people`
- `something to shred`
- `beer for 20 people`
- `Quero fazer carne de panela`

Traditional keyword search can fail in this scenario because it depends too much on exact terms.

This POC uses semantic search to connect customer intent with the right products, complementary items, and suggested quantities.

## Demo Examples

### Barbecue basket

Query:

```text
barbecue for 10 people
```

Expected result:

```text
Picanha bovina       2 kg
Fraldinha bovina     2 kg
Contra file bovino   1,5 kg
Cerveja Pilsen       30 unidades
Farofa pronta        2 pacotes
Pao de alho          5 pacotes
Sal grosso           1 pacote
```

### Direct product intent

Query:

```text
beer for 20 people
```

Expected result:

```text
Cerveja Pilsen       60 unidades
```

### Recipe intent

Query:

```text
chicken stroganoff for 5 people
```

Expected result:

```text
Peito de frango em cubos
Creme de leite
Batata palha
Alho
Cebola
```

## Key Features

- Semantic product discovery by cooking intention
- Product enrichment layer for search
- Embedding-based search architecture
- Qdrant vector database support
- Optional OpenAI embeddings provider
- Context filtering to avoid irrelevant results
- Quantity calculation based on number of people
- Portuguese and English query support
- Basic typo support, such as `strognoff`
- React demo UI with add-to-cart interaction
- Docker Compose setup with frontend, backend, and Qdrant

## Architecture

```text
User
  -> React frontend
  -> FastAPI backend
  -> Semantic enrichment
  -> Embedding provider
  -> Qdrant vector database
  -> Context filtering and quantity calculation
  -> Search results
```

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, Vite, TypeScript |
| Backend | Python, FastAPI, Pydantic |
| Vector database | Qdrant |
| Embeddings | Mock provider by default, OpenAI optional |
| Local runtime | Docker Compose |

## Project Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── catalog/        # Mock catalog and product models
│   │   ├── embeddings/     # Mock and OpenAI embedding providers
│   │   ├── search/         # Indexing, search, ranking, filtering, quantities
│   │   ├── semantic/       # Semantic enrichment and vector text generation
│   │   ├── vector/         # In-memory and Qdrant vector stores
│   │   └── main.py         # FastAPI routes
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── api.ts
│   │   ├── App.tsx
│   │   └── styles.css
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
└── README.md
```

## How It Works

1. The catalog starts with basic product data.
2. The backend enriches each product with semantic search fields.
3. The enriched text is converted into an embedding.
4. Product vectors are stored in Qdrant.
5. The user query is also converted into an embedding.
6. Qdrant returns the closest products by vector similarity.
7. The backend applies business rules and context filtering.
8. If the query has a number of people, quantities are calculated.
9. The frontend displays the basket-ready recommendation.

## Why Semantic Enrichment Matters

The system does not vectorize only product names.

A product name like `Acem bovino` is too short to explain when it should be used.

Instead, the vectorized text includes:

- preparation methods
- recipe intents
- texture after cooking
- recommended uses
- restrictions
- tags

This allows the system to understand that a product can be good for stew, pressure cooking, slow cooking, soup, barbecue, stroganoff, or shredding.

## Running With Docker Compose

Create your local env file:

```bash
cp .env.example .env
```

Start the full stack:

```bash
docker compose up --build
```

Open:

- Frontend: http://localhost:5173
- Backend API: http://localhost:3333
- FastAPI docs: http://localhost:3333/docs
- Qdrant: http://localhost:6333

Index products into Qdrant:

```bash
curl -X POST http://localhost:3333/index-products
```

Test search:

```bash
curl -X POST http://localhost:3333/search \
  -H "Content-Type: application/json" \
  -d '{"query":"barbecue for 10 people","limit":8}'
```

## Running Locally Without Docker

Backend:

```bash
python3 -m venv backend/.venv
source backend/.venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload --port 3333
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Environment Variables

```env
EMBEDDING_PROVIDER=mock
VECTOR_STORE=qdrant
QDRANT_COLLECTION=meat_semantic_products
OPENAI_API_KEY=
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

By default, the project uses a deterministic mock embedding provider.

To use OpenAI embeddings:

```bash
export EMBEDDING_PROVIDER=openai
export OPENAI_API_KEY="your-api-key"
export OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

Never commit API keys. Use environment variables or a secret manager.

## API Endpoints

### `GET /products`

Returns the mock product catalog.

### `POST /index-products`

Enriches products, generates embeddings, and stores vectors in the selected vector store.

### `POST /search`

Request:

```json
{
  "query": "barbecue for 10 people",
  "limit": 8
}
```

Response includes:

- product metadata
- similarity score
- recommendation explanation
- suggested quantity when available

## Production Evolution

For production, the main product catalog should remain unchanged.

The catalog should continue to own:

- product name
- price
- stock
- images
- availability

The semantic search layer should be a separate index.

Suggested production flow:

1. Read products from the official catalog API.
2. Generate semantic metadata with rules or an LLM.
3. Build the vector text from enriched attributes.
4. Generate embeddings with a real embedding model.
5. Store vectors in Qdrant or Postgres with pgvector.
6. Return product IDs from semantic search.
7. Fetch real price and stock from the official catalog API.

This keeps the core e-commerce catalog safe while enabling better discovery.

## Business Impact

This kind of AI search can help solve real e-commerce problems:

- reduce zero-result searches
- help customers who do not know product names
- recommend complementary products
- calculate quantities for events or recipes
- improve conversion
- increase average order value

The main idea is to move from keyword search to intention-based shopping.

## Roadmap

- Replace mock embeddings with OpenAI embeddings in production mode
- Add automated evaluation for expected search results
- Add product images and real catalog availability
- Add analytics for search conversion and add-to-cart rate
- Add LLM-based catalog enrichment pipeline
- Deploy frontend to S3 + CloudFront
- Deploy backend and Qdrant to EC2 or ECS
