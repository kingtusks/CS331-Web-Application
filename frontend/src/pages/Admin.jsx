import { useCallback, useEffect, useState } from 'react'
import { api, money } from '../api.js'

const STATUSES = ['Pending', 'Shipped', 'Delivered', 'Cancelled']

function Login({ onLogin, notify }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    try {
      const res = await api('/admin/login', { method: 'POST', body: { username, password } })
      sessionStorage.setItem('adminToken', res.token)
      onLogin(res.admin)
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  return (
    <form className="panel narrow" onSubmit={submit}>
      <h2>Staff sign in</h2>
      <label className="field"><span>Username</span><input required value={username} onChange={(e) => setUsername(e.target.value)} /></label>
      <label className="field"><span>Password</span><input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} /></label>
      <button className="btn primary">Sign in</button>
    </form>
  )
}

function OrdersTab({ notify }) {
  const [orders, setOrders] = useState([])

  const load = useCallback(() => {
    api('/admin/orders', { admin: true }).then(setOrders).catch((e) => notify(e.message, 'error'))
  }, [notify])
  useEffect(() => { load() }, [load])

  const changeStatus = async (order, status) => {
    try {
      await api(`/admin/orders/${order.OrderID}/status`, { method: 'PATCH', body: { status }, admin: true })
      notify(`Order #${order.OrderID} is now ${status}`)
    } catch (e) {
      notify(e.message, 'error')
    }
    load()
  }

  return (
    <div className="table-wrap">
      <table className="table">
        <thead>
          <tr><th>Order</th><th>Date</th><th>Customer</th><th>Items</th><th>Total</th><th>Paid by</th><th>Status</th></tr>
        </thead>
        <tbody>
          {orders.map((o) => (
            <tr key={o.OrderID}>
              <td>#{o.OrderID}</td>
              <td>{o.OrderDate}</td>
              <td>{o.Customer}</td>
              <td>{o.Items.map((i) => `${i.Quantity} × ${i.Title}`).join(', ')}</td>
              <td>{money(o.TotalAmount)}</td>
              <td>{o.Method}</td>
              <td>
                <select
                  aria-label={`Status of order ${o.OrderID}`}
                  value={o.ShippingStatus}
                  disabled={o.ShippingStatus === 'Cancelled'}
                  onChange={(e) => changeStatus(o, e.target.value)}
                >
                  {STATUSES.map((s) => <option key={s}>{s}</option>)}
                </select>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function BookRow({ book, notify, onSaved }) {
  const [price, setPrice] = useState(book.Price)
  const [stock, setStock] = useState(book.StockQty)

  const save = async () => {
    try {
      await api(`/admin/books/${book.ISBN}`, {
        method: 'PUT', admin: true,
        body: { price: String(price), stock_qty: Number(stock) },
      })
      notify(`Saved ${book.Title}`)
    } catch (e) {
      notify(e.message, 'error')
    }
    onSaved()
  }

  return (
    <tr>
      <td>{book.Title}<div className="muted small">{book.ISBN}</div></td>
      <td>{book.Authors}</td>
      <td><input className="num" aria-label={`Price of ${book.Title}`} value={price} onChange={(e) => setPrice(e.target.value)} /></td>
      <td><input className="num" aria-label={`Stock of ${book.Title}`} value={stock} onChange={(e) => setStock(e.target.value)} /></td>
      <td><button className="btn small" onClick={save}>Save</button></td>
    </tr>
  )
}

function AddBook({ authors, categories, notify, onAdded, reloadAuthors }) {
  const blank = { isbn: '', title: '', edition: 1, price: '', publication_year: '', stock_qty: '', author_ids: [], category_ids: [] }
  const [form, setForm] = useState(blank)
  const [newAuthor, setNewAuthor] = useState('')

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value })
  const toggle = (key, id) =>
    setForm({
      ...form,
      [key]: form[key].includes(id) ? form[key].filter((x) => x !== id) : [...form[key], id],
    })

  const addAuthor = async () => {
    if (!newAuthor.trim()) return
    try {
      const res = await api('/admin/authors', { method: 'POST', admin: true, body: { name: newAuthor.trim() } })
      setNewAuthor('')
      await reloadAuthors()
      setForm((f) => ({ ...f, author_ids: [...f.author_ids, res.AuthorID] }))
    } catch (e) {
      notify(e.message, 'error')
    }
  }

  const submit = async (e) => {
    e.preventDefault()
    try {
      await api('/admin/books', {
        method: 'POST', admin: true,
        body: {
          ...form,
          edition: Number(form.edition) || null,
          publication_year: form.publication_year ? Number(form.publication_year) : null,
          stock_qty: Number(form.stock_qty),
          price: String(form.price),
        },
      })
      notify(`Added ${form.title}`)
      setForm(blank)
      onAdded()
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  return (
    <form className="panel" onSubmit={submit}>
      <h3>Add a book</h3>
      <div className="grid2">
        <label className="field"><span>ISBN</span><input required maxLength={13} value={form.isbn} onChange={set('isbn')} /></label>
        <label className="field"><span>Title</span><input required value={form.title} onChange={set('title')} /></label>
        <label className="field"><span>Price</span><input required value={form.price} onChange={set('price')} /></label>
        <label className="field"><span>Copies in stock</span><input required value={form.stock_qty} onChange={set('stock_qty')} /></label>
        <label className="field"><span>Edition</span><input value={form.edition} onChange={set('edition')} /></label>
        <label className="field"><span>Publication year</span><input value={form.publication_year} onChange={set('publication_year')} /></label>
      </div>
      <fieldset>
        <legend>Authors (at least one)</legend>
        <div className="checks">
          {authors.map((a) => (
            <label key={a.AuthorID} className="check">
              <input type="checkbox" checked={form.author_ids.includes(a.AuthorID)} onChange={() => toggle('author_ids', a.AuthorID)} />
              <span>{a.Name}</span>
            </label>
          ))}
        </div>
        <div className="inline">
          <input aria-label="New author name" placeholder="New author name" value={newAuthor} onChange={(e) => setNewAuthor(e.target.value)} />
          <button type="button" className="btn small" onClick={addAuthor}>Add author</button>
        </div>
      </fieldset>
      <fieldset>
        <legend>Categories (at least one)</legend>
        <div className="checks">
          {categories.map((c) => (
            <label key={c.CategoryID} className="check">
              <input type="checkbox" checked={form.category_ids.includes(c.CategoryID)} onChange={() => toggle('category_ids', c.CategoryID)} />
              <span>{c.Name}</span>
            </label>
          ))}
        </div>
      </fieldset>
      <button className="btn primary">Add book</button>
    </form>
  )
}

function BooksTab({ notify }) {
  const [books, setBooks] = useState([])
  const [authors, setAuthors] = useState([])
  const [categories, setCategories] = useState([])

  const load = useCallback(() => {
    api('/books').then(setBooks).catch((e) => notify(e.message, 'error'))
  }, [notify])
  const loadAuthors = useCallback(() => api('/authors').then(setAuthors), [])

  useEffect(() => {
    load()
    loadAuthors()
    api('/categories').then(setCategories)
  }, [load, loadAuthors])

  return (
    <div className="stack">
      <div className="table-wrap">
        <table className="table">
          <thead><tr><th>Book</th><th>Authors</th><th>Price</th><th>In stock</th><th /></tr></thead>
          <tbody>
            {books.map((b) => (
              <BookRow key={`${b.ISBN}-${b.Price}-${b.StockQty}`} book={b} notify={notify} onSaved={load} />
            ))}
          </tbody>
        </table>
      </div>
      <AddBook authors={authors} categories={categories} notify={notify} onAdded={load} reloadAuthors={loadAuthors} />
    </div>
  )
}

function ReportTab({ notify }) {
  const [report, setReport] = useState(null)
  useEffect(() => {
    api('/admin/report', { admin: true }).then(setReport).catch((e) => notify(e.message, 'error'))
  }, [notify])
  if (!report) return <p className="muted">Loading report…</p>

  return (
    <div className="report">
      <div>
        <h3>Revenue by order status</h3>
        <table className="table">
          <thead><tr><th>Status</th><th>Orders</th><th>Total</th></tr></thead>
          <tbody>{report.revenue_by_status.map((r) => (
            <tr key={r.Status}><td>{r.Status}</td><td>{r.Orders}</td><td>{money(r.Total)}</td></tr>
          ))}</tbody>
        </table>
      </div>
      <div>
        <h3>Best sellers (cancelled orders excluded)</h3>
        <table className="table">
          <thead><tr><th>Title</th><th>Copies sold</th></tr></thead>
          <tbody>{report.best_sellers.map((r) => (
            <tr key={r.Title}><td>{r.Title}</td><td>{r.CopiesSold}</td></tr>
          ))}</tbody>
        </table>
      </div>
      <div>
        <h3>Books per category</h3>
        <table className="table">
          <thead><tr><th>Category</th><th>Books</th></tr></thead>
          <tbody>{report.books_per_category.map((r) => (
            <tr key={r.Category}><td>{r.Category}</td><td>{r.Books}</td></tr>
          ))}</tbody>
        </table>
      </div>
      <div>
        <h3>Customers with more than one order</h3>
        {report.repeat_customers.length === 0 ? (
          <p className="muted">No repeat customers yet.</p>
        ) : (
          <table className="table">
            <thead><tr><th>Customer</th><th>Orders</th><th>Total spent</th></tr></thead>
            <tbody>{report.repeat_customers.map((r) => (
              <tr key={r.Customer}><td>{r.Customer}</td><td>{r.Orders}</td><td>{money(r.TotalSpent)}</td></tr>
            ))}</tbody>
          </table>
        )}
      </div>
    </div>
  )
}

export default function Admin({ notify }) {
  const [admin, setAdmin] = useState(null)
  const [section, setSection] = useState('orders')
  const hasToken = !!sessionStorage.getItem('adminToken')

  // After a page refresh the token is still in sessionStorage; probe it once.
  useEffect(() => {
    if (!hasToken || admin) return
    api('/admin/orders', { admin: true })
      .then(() => setAdmin({ Name: 'Staff member' }))
      .catch(() => sessionStorage.removeItem('adminToken'))
  }, [hasToken, admin])

  const logout = async () => {
    try { await api('/admin/logout', { method: 'POST', admin: true }) } catch { /* ignore */ }
    sessionStorage.removeItem('adminToken')
    setAdmin(null)
  }

  if (!admin) return <Login onLogin={setAdmin} notify={notify} />

  return (
    <section>
      <div className="account-head">
        <h2>Staff area</h2>
        <div className="inline">
          <span className="muted">{admin.Name}</span>
          <button className="btn" onClick={logout}>Sign out</button>
        </div>
      </div>
      <div className="subnav" role="tablist">
        {[['orders', 'Orders'], ['books', 'Books'], ['report', 'Sales report']].map(([id, label]) => (
          <button key={id} role="tab" aria-selected={section === id}
            className={section === id ? 'sub-btn active' : 'sub-btn'} onClick={() => setSection(id)}>
            {label}
          </button>
        ))}
      </div>
      {section === 'orders' && <OrdersTab notify={notify} />}
      {section === 'books' && <BooksTab notify={notify} />}
      {section === 'report' && <ReportTab notify={notify} />}
    </section>
  )
}
