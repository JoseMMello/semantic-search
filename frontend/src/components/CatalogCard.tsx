import type { Product } from "../api";

function formatPrice(price: number): string {
  return `R$ ${price.toFixed(2).replace(".", ",")}`;
}

type Props = { product: Product };

export function CatalogCard({ product }: Props) {
  const { metadata } = product;
  return (
    <article className="catalog-card">
      <div className="catalog-card-top">
        <h3>{metadata.name}</h3>
        <span
          className={`avail-dot ${metadata.availability ? "avail-on" : "avail-off"}`}
          title={metadata.availability ? "Disponível" : "Indisponível"}
        />
      </div>
      <p className="catalog-meta">{metadata.brand} · {metadata.weight}</p>
      <p className="catalog-price">{formatPrice(metadata.price)}</p>
      <div className="tags compact">
        {metadata.tags.slice(0, 4).map((tag) => (
          <span key={tag} className="tag">{tag}</span>
        ))}
      </div>
    </article>
  );
}
