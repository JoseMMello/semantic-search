export function SkeletonCard() {
  return (
    <div className="skeleton-card" aria-hidden="true">
      <div className="skeleton-row">
        <div className="sk sk-badge" />
        <div className="sk sk-title" />
        <div className="sk sk-score" />
      </div>
      <div className="sk sk-bar" />
      <div className="sk sk-text" />
      <div className="sk sk-text short" />
      <div className="skeleton-tags">
        <div className="sk sk-tag" />
        <div className="sk sk-tag" />
        <div className="sk sk-tag" />
      </div>
    </div>
  );
}
