// There are no cover images in the database, so each volume gets a printed-screentone
// cover whose colour comes from its ISBN.
function hueFor(isbn) {
  let h = 0
  for (const ch of String(isbn)) h = (h * 31 + ch.charCodeAt(0)) % 360
  return h
}

export default function Cover({ isbn, title, size = 'md' }) {
  const hue = hueFor(isbn)
  return (
    <div
      className={`cover cover-${size}`}
      style={{ '--cover-hue': hue }}
      role="img"
      aria-label={`Cover of ${title}`}
    >
      <span className="cover-title">{title}</span>
    </div>
  )
}
