export type ProductMetadata = {
  externalId: string;
  name: string;
  category: string;
  brand: string;
  weight: string;
  price: number;
  availability: boolean;
  preparationMethods: string[];
  recipeIntents: string[];
  textureAfterCooking: string;
  recommendedFor: string[];
  notRecommendedFor: string[];
  tags: string[];
};

export type Product = {
  id: string;
  document: string;
  metadata: ProductMetadata;
};

export type EnrichedProduct = Product & {
  vectorText: string;
  semanticSource: "metadata" | "document";
};

export type SearchResult = {
  product: EnrichedProduct;
  score: number;
  explanation: string;
  suggestedQuantity: {
    people: number;
    quantity: number;
    unit: string;
    label: string;
    rationale: string;
  } | null;
};

export async function searchProducts(query: string): Promise<SearchResult[]> {
  const response = await fetch("/api/search", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ query, limit: 8 })
  });

  if (!response.ok) {
    throw new Error("Nao foi possivel buscar produtos agora.");
  }

  const payload = (await response.json()) as { results: SearchResult[] };
  return payload.results;
}

export async function listProducts(): Promise<Product[]> {
  const response = await fetch("/api/products");

  if (!response.ok) {
    throw new Error("Nao foi possivel carregar o catalogo.");
  }

  const payload = (await response.json()) as { products: Product[] };
  return payload.products;
}

export async function indexProducts(): Promise<number> {
  const response = await fetch("/api/index-products", {
    method: "POST"
  });

  if (!response.ok) {
    throw new Error("Nao foi possivel indexar os produtos.");
  }

  const payload = (await response.json()) as { indexed: number };
  return payload.indexed;
}
