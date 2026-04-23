type Props = { cartCount: number };

export function Header({ cartCount }: Props) {
  return (
    <header className="site-header">
      <div className="header-inner">
        <div className="logo">
          <span className="logo-name">Semantic<strong>Search</strong></span>
          <span className="poc-badge">POC</span>
        </div>
        <p className="header-sub">Busca por intenção culinária com embeddings</p>
        <div className="cart-indicator" aria-label={`${cartCount} itens no carrinho`}>
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
            <path d="M1 1h2.5l1.6 8.4a2 2 0 0 0 2 1.6h7.3a2 2 0 0 0 2-1.6L18 5H5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="7.5" cy="16.5" r="1.2" fill="currentColor" />
            <circle cx="14.5" cy="16.5" r="1.2" fill="currentColor" />
          </svg>
          {cartCount > 0 && <span className="cart-badge">{cartCount}</span>}
        </div>
      </div>
    </header>
  );
}
