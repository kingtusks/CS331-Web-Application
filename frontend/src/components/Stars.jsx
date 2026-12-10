export default function Stars({ avg, count }) {
  if (!count) return <span className="muted">No reviews yet</span>
  return (
    <span className="rating" title={`${avg} out of 5`}>
      <span className="rating-num">{Number(avg).toFixed(1)}</span> of 5
      <span className="muted"> ({count} {count === 1 ? 'review' : 'reviews'})</span>
    </span>
  )
}
