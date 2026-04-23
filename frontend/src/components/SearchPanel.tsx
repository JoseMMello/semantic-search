import { FormEvent } from "react";

const examples = [
  "Quero fazer carne de panela",
  "Quero fazer churrasco para 10 pessoas",
  "Quero algo para desfiar",
  "Quero uma carne macia para bife",
  "Quero fazer sopa para 6 pessoas",
  "Quero comprar somente cebola",
];

type Props = {
  query: string;
  onChange: (q: string) => void;
  onSubmit: (e?: FormEvent<HTMLFormElement>) => void;
  onExample: (example: string) => void;
  onIndex: () => void;
  status: string;
  isLoading: boolean;
};

export function SearchPanel({ query, onChange, onSubmit, onExample, onIndex, status, isLoading }: Props) {
  return (
    <section className="search-panel" aria-label="Busca por intenção culinária" aria-busy={isLoading}>
      <form onSubmit={onSubmit} className="search-form">
        <label htmlFor="query">O que você quer cozinhar hoje?</label>
        <div className="search-row">
          <input
            id="query"
            value={query}
            onChange={(e) => onChange(e.target.value)}
            placeholder="Ex.: Quero fazer carne de panela..."
            autoComplete="off"
          />
          <button type="submit" className="btn-primary" disabled={isLoading}>
            {isLoading ? "Buscando…" : "Buscar"}
          </button>
        </div>
      </form>

      <p className="examples-label">Tente um exemplo:</p>
      <div className="examples" aria-label="Exemplos de busca">
        {examples.map((example) => (
          <button
            type="button"
            key={example}
            className="example-chip"
            disabled={isLoading}
            onClick={() => onExample(example)}
          >
            {example}
          </button>
        ))}
      </div>

      <div className="status-row">
        <span className="status-text">{status}</span>
        <button type="button" className="btn-secondary" onClick={onIndex} disabled={isLoading}>
          Reindexar produtos
        </button>
      </div>
    </section>
  );
}
