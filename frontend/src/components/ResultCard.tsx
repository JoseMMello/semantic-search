import type { SearchResult } from "../api";

function getScoreClass(score: number): string {
  if (score >= 0.8) return "score-high";
  if (score >= 0.6) return "score-mid";
  return "score-low";
}

type Props = {
  result: SearchResult;
  rank: number;
  inCart: boolean;
  onToggleCart: () => void;
};

export function ResultCard({ result, rank, inCart, onToggleCart }: Props) {
  const { product, score, explanation, suggestedQuantity } = result;
  const pct = Math.round(score * 100);
  const scoreClass = getScoreClass(score);

  const cartLabel = suggestedQuantity
    ? `Adicionar · ${Math.ceil(suggestedQuantity.quantity)} un.`
    : "Adicionar ao carrinho";

  return (
    <article className={`result-card ${scoreClass}`}>
      <div className="card-header">
        <div className="card-header-left">
          <span className="rank-badge">#{rank}</span>
          <h3>{product.metadata.name}</h3>
        </div>
        <span className={`score-value ${scoreClass}`}>{pct}%</span>
      </div>

      <div className="score-progress">
        <div className={`score-bar ${scoreClass}`} style={{ width: `${pct}%` }} />
      </div>

      <p className="card-explanation">{explanation}</p>

      {suggestedQuantity && (
        <div className="quantity-box">
          <strong>{suggestedQuantity.label}</strong>
          <span>{suggestedQuantity.rationale}</span>
        </div>
      )}

      <div className="tags">
        {product.metadata.tags.map((tag) => (
          <span key={tag} className="tag">{tag}</span>
        ))}
      </div>

      <button
        className={`btn-cart ${inCart ? "btn-cart-added" : ""}`}
        onClick={onToggleCart}
      >
        {inCart ? (
          <>
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden="true">
              <path d="M2 7l3.5 3.5L12 3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            Adicionado
          </>
        ) : cartLabel}
      </button>
    </article>
  );
}
