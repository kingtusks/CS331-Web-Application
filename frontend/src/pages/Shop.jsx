import { useEffect, useState } from 'react'
import { api, money } from '../api.js'
import Cover from '../components/Cover.jsx'
import Stars from '../components/Stars.jsx'

function BookDialog({ isbn, onClose, onAdd }) {
  const [book, setBook] = useState(null)
  const [reviews, setReviews] = useState([])

  useEffect(() => {
    api(`/books/${isbn}`).then(setBook)
    api(`/books/${isbn}/reviews`).then(setReviews)
  }, [isbn])

  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  if (!book) return null
  return (
    <div className="overlay" onClick={onClose}>
      <div
        className="dialog"
        role="dialog"
        aria-modal="true"
        aria-label={book.Title}
        onClick={(e) => e.stopPropagation()}
      >
        <button className="dialog-close link-btn" onClick={onClose}>Close</button>
        <div className="dialog-head">
          <Cover isbn={book.ISBN} title={book.Title} size="lg" />
          <div>
            <h2>{book.Title}</h2>
            <p className="muted">{book.Authors}</p>
            <p>{book.Categories}</p>
            <p className="muted">
              Edition {book.Edition} · {book.PublicationYear} · ISBN {book.ISBN}
            </p>
            <p className="price">{money(book.Price)}</p>
            <button
              className="btn primary"
              disabled={book.StockQty < 1}
              onClick={() => onAdd(book)}
            >
              {book.StockQty < 1 ? 'Out of stock' : 'Add to cart'}
            </button>
          </div>
        </div>
        <h3>Reviews</h3>
        {reviews.length === 0 && (
          <p className="muted">No reviews yet. Customers who buy this book can review it from My account.</p>
        )}
        <ul className="reviews">
          {reviews.map((r, i) => (
            <li key={i}>
              <strong>{r.Rating} of 5</strong> <span className="muted">by {r.Reviewer}, {r.ReviewDate}</span>
              {r.Comment && <p>{r.Comment}</p>}
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}

export default function Shop({ onAdd, notify }) {
  const [books, setBooks] = useState([])
  const [categories, setCategories] = useState([])
  const [q, setQ] = useState('')
  const [categoryId, setCategoryId] = useState('')
  const [openIsbn, setOpenIsbn] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api('/categories').then(setCategories).catch((e) => notify(e.message, 'error'))
  }, [notify])

  useEffect(() => {
    const timer = setTimeout(() => {
      const params = new URLSearchParams()
      if (q.trim()) params.set('q', q.trim())
      if (categoryId) params.set('category_id', categoryId)
      setLoading(true)
      api(`/books?${params}`)
        .then(setBooks)
        .catch((e) => notify(e.message, 'error'))
        .finally(() => setLoading(false))
    }, 200)
    return () => clearTimeout(timer)
  }, [q, categoryId, notify])

  return (
    <section>
      <div className="toolbar">
        <label className="field grow">
          <span>Search by title or author</span>
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Naruto, Toriyama…" />
        </label>
        <label className="field">
          <span>Category</span>
          <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
            <option value="">All categories</option>
            {categories.map((c) => (
              <option key={c.CategoryID} value={c.CategoryID}>{c.Name}</option>
            ))}
          </select>
        </label>
      </div>

      {!loading && books.length === 0 && (
        <p className="empty">No books match that search. Clear the filters to see the whole shelf.</p>
      )}

      <ul className="shelf">
        {books.map((b) => (
          <li key={b.ISBN} className="volume">
            <button className="cover-btn" onClick={() => setOpenIsbn(b.ISBN)} aria-label={`Details for ${b.Title}`}>
              <Cover isbn={b.ISBN} title={b.Title} />
            </button>
            <div className="volume-info">
              <h3>{b.Title}</h3>
              <p className="muted">{b.Authors}</p>
              <p className="small">{b.Categories}</p>
              <Stars avg={b.AvgRating} count={b.ReviewCount} />
              <div className="volume-foot">
                <span className="price">{money(b.Price)}</span>
                {b.StockQty < 1 && <span className="stock out">Out of stock</span>}
                {b.StockQty >= 1 && b.StockQty <= 5 && <span className="stock low">Only {b.StockQty} left</span>}
              </div>
              <button className="btn primary" disabled={b.StockQty < 1} onClick={() => onAdd(b)}>
                Add to cart
              </button>
            </div>
          </li>
        ))}
      </ul>

      {openIsbn && (
        <BookDialog isbn={openIsbn} onClose={() => setOpenIsbn(null)} onAdd={onAdd} />
      )}
    </section>
  )
}
