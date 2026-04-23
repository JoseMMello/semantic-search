import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { indexProducts, listProducts, searchProducts, type Product, type SearchResult } from "./api";
import { Header } from "./components/Header";
import { SearchPanel } from "./components/SearchPanel";
import { ResultCard } from "./components/ResultCard";
import { CatalogCard } from "./components/CatalogCard";
import { SkeletonCard } from "./components/SkeletonCard";
import "./styles.css";

type CartItem = {
  productId: string;
  name: string;
  quantityLabel: string;
};

export function App() {
  const [query, setQuery] = useState("Quero fazer carne de panela");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [status, setStatus] = useState("Pronto para buscar por intenção culinária.");
  const [isLoading, setIsLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [cart, setCart] = useState<CartItem[]>([]);
  const activeRequestId = useRef(0);
  const isRequestInFlight = useRef(false);

  const topProductNames = useMemo(
    () => results.slice(0, 4).map((r) => r.product.metadata.name).join(", "),
    [results]
  );

  const cartIds = useMemo(() => new Set(cart.map((i) => i.productId)), [cart]);

  useEffect(() => {
    listProducts()
      .then(setProducts)
      .catch((error: Error) => setStatus(error.message));
  }, []);

  function toggleCart(result: SearchResult) {
    const { product, suggestedQuantity } = result;
    setCart((prev) => {
      if (prev.some((i) => i.productId === product.id)) {
        return prev.filter((i) => i.productId !== product.id);
      }
      const quantityLabel = suggestedQuantity
        ? formatQty(suggestedQuantity.quantity, suggestedQuantity.unit)
        : "1 unidade";
      return [...prev, { productId: product.id, name: product.metadata.name, quantityLabel }];
    });
  }

  async function runSearch(searchQuery: string) {
    const trimmedQuery = searchQuery.trim();
    if (isRequestInFlight.current) return;
    if (trimmedQuery.length < 2) {
      setStatus("Digite uma intenção culinária com pelo menos 2 caracteres.");
      return;
    }

    const requestId = ++activeRequestId.current;
    isRequestInFlight.current = true;
    setIsLoading(true);
    setHasSearched(true);
    setStatus("Gerando embedding e consultando o índice vetorial…");

    try {
      const nextResults = await searchProducts(trimmedQuery);
      if (requestId !== activeRequestId.current) return;
      setResults(nextResults);
      setStatus(
        `Busca concluída. Mais relevantes: ${nextResults
          .slice(0, 3)
          .map((r) => r.product.metadata.name)
          .join(", ")}.`
      );
    } catch (error) {
      if (requestId === activeRequestId.current) {
        setStatus(error instanceof Error ? error.message : "Erro inesperado na busca.");
      }
    } finally {
      if (requestId === activeRequestId.current) {
        setIsLoading(false);
        isRequestInFlight.current = false;
      }
    }
  }

  async function handleIndex() {
    if (isRequestInFlight.current) return;
    isRequestInFlight.current = true;
    setIsLoading(true);
    setStatus("Enriquecendo catálogo e atualizando índice vetorial…");

    try {
      const indexed = await indexProducts();
      setStatus(`${indexed} produtos enriquecidos e indexados com sucesso.`);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Erro inesperado ao indexar.");
    } finally {
      setIsLoading(false);
      isRequestInFlight.current = false;
    }
  }

  function handleSubmit(e?: FormEvent<HTMLFormElement>) {
    e?.preventDefault();
    void runSearch(query);
  }

  function handleExample(example: string) {
    setQuery(example);
    void runSearch(example);
  }

  return (
    <>
      <Header cartCount={cart.length} />
      <main className="page-shell">
        <SearchPanel
          query={query}
          onChange={setQuery}
          onSubmit={handleSubmit}
          onExample={handleExample}
          onIndex={handleIndex}
          status={status}
          isLoading={isLoading}
        />

        {hasSearched && (
          <section className="results-section">
            <div className="section-heading">
              <p className="eyebrow">Resultados por similaridade semântica</p>
              {results.length > 0 && !isLoading && <h2>{topProductNames}</h2>}
            </div>
            <div className="results-grid">
              {isLoading
                ? Array.from({ length: 4 }).map((_, i) => <SkeletonCard key={i} />)
                : results.map((result, index) => (
                    <ResultCard
                      key={result.product.id}
                      result={result}
                      rank={index + 1}
                      inCart={cartIds.has(result.product.id)}
                      onToggleCart={() => toggleCart(result)}
                    />
                  ))}
            </div>
          </section>
        )}

        <section className="catalog-section">
          <div className="section-heading">
            <p className="eyebrow">Catálogo mockado</p>
            <h2>{products.length} produtos base</h2>
          </div>
          <div className="catalog-grid">
            {products.map((product) => (
              <CatalogCard key={product.id} product={product} />
            ))}
          </div>
        </section>
      </main>
    </>
  );
}

function formatQty(quantity: number, unit: string): string {
  const q = Number.isInteger(quantity) ? String(quantity) : quantity.toFixed(1).replace(".", ",");
  return `${q} ${unit}`;
}
