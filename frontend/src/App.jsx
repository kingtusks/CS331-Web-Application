import { useCallback, useEffect, useState } from 'react'
import Shop from './pages/Shop.jsx'
import Cart from './pages/Cart.jsx'
import Account from './pages/Account.jsx'
import Admin from './pages/Admin.jsx'

const TABS = [
  { id: 'shop', label: 'Shop' },
  { id: 'cart', label: 'Cart' },
  { id: 'account', label: 'My account' },
  { id: 'admin', label: 'Staff' },
]

function loadCustomer() {
  try {
    return JSON.parse(localStorage.getItem('customer') || 'null')
  } catch {
    return null
  }
}

export default function App() {
  const [tab, setTab] = useState('shop')
  const [customer, setCustomerState] = useState(loadCustomer)
  const [cart, setCart] = useState([])
  const [notice, setNotice] = useState(null)

  const setCustomer = useCallback((c) => {
    setCustomerState(c)
    if (c) localStorage.setItem('customer', JSON.stringify(c))
    else localStorage.removeItem('customer')
  }, [])

  const notify = useCallback((text, type = 'ok') => setNotice({ text, type }), [])

  useEffect(() => {
    if (!notice) return undefined
    const timer = setTimeout(() => setNotice(null), 6000)
    return () => clearTimeout(timer)
  }, [notice])

  const addToCart = (book) => {
    setCart((lines) => {
      const existing = lines.find((l) => l.isbn === book.ISBN)
      if (existing) {
        return lines.map((l) => (l.isbn === book.ISBN ? { ...l, quantity: l.quantity + 1 } : l))
      }
      return [...lines, { isbn: book.ISBN, title: book.Title, price: Number(book.Price), quantity: 1 }]
    })
    notify(`${book.Title} added to your cart`)
  }

  const cartCount = cart.reduce((n, l) => n + l.quantity, 0)

  return (
    <div className="app">
      <header className="topbar">
        <div className="wordmark">
          <span className="wordmark-name">Group 15 Bookstore</span>
          <span className="wordmark-sub">Manga volumes, shipped</span>
        </div>
        <nav aria-label="Main">
          {TABS.map((t) => (
            <button
              key={t.id}
              className={tab === t.id ? 'nav-btn active' : 'nav-btn'}
              aria-current={tab === t.id ? 'page' : undefined}
              onClick={() => setTab(t.id)}
            >
              {t.label}
              {t.id === 'cart' && cartCount > 0 && <span className="badge">{cartCount}</span>}
            </button>
          ))}
        </nav>
        <div className="who">
          {customer ? `Signed in as ${customer.FirstName}` : 'Not signed in'}
        </div>
      </header>

      <div className="notice-slot" aria-live="polite">
        {notice && (
          <div className={`notice ${notice.type}`} role={notice.type === 'error' ? 'alert' : 'status'}>
            <span>{notice.text}</span>
            <button className="link-btn" onClick={() => setNotice(null)}>Dismiss</button>
          </div>
        )}
      </div>

      <main>
        {tab === 'shop' && <Shop onAdd={addToCart} notify={notify} />}
        {tab === 'cart' && (
          <Cart
            cart={cart}
            setCart={setCart}
            customer={customer}
            notify={notify}
            goTo={setTab}
          />
        )}
        {tab === 'account' && (
          <Account customer={customer} setCustomer={setCustomer} notify={notify} />
        )}
        {tab === 'admin' && <Admin notify={notify} />}
      </main>
    </div>
  )
}
