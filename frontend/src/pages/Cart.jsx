import { useState } from 'react'
import { api, money } from '../api.js'

const METHODS = ['Credit Card', 'PayPal', 'Wallet']

export default function Cart({ cart, setCart, customer, notify, goTo }) {
  const [method, setMethod] = useState(METHODS[0])
  const [busy, setBusy] = useState(false)

  const total = cart.reduce((sum, l) => sum + l.price * l.quantity, 0)

  const setQty = (isbn, quantity) =>
    setCart((lines) =>
      lines
        .map((l) => (l.isbn === isbn ? { ...l, quantity } : l))
        .filter((l) => l.quantity > 0),
    )

  const placeOrder = async () => {
    setBusy(true)
    try {
      const order = await api('/orders', {
        method: 'POST',
        body: {
          customer_id: customer.CustomerID,
          method,
          items: cart.map((l) => ({ isbn: l.isbn, quantity: l.quantity })),
        },
      })
      setCart([])
      notify(`Order #${order.OrderID} placed. Total charged: ${money(order.TotalAmount)}.`)
      goTo('account')
    } catch (e) {
      notify(e.message, 'error')
    } finally {
      setBusy(false)
    }
  }

  if (cart.length === 0) {
    return (
      <section>
        <h2>Your cart</h2>
        <p className="empty">Your cart is empty. Pick a few volumes from the shop.</p>
        <button className="btn" onClick={() => goTo('shop')}>Browse the shop</button>
      </section>
    )
  }

  return (
    <section className="narrow">
      <h2>Your cart</h2>
      <table className="table">
        <thead>
          <tr><th>Book</th><th>Price</th><th>Quantity</th><th>Subtotal</th></tr>
        </thead>
        <tbody>
          {cart.map((l) => (
            <tr key={l.isbn}>
              <td>{l.title}</td>
              <td>{money(l.price)}</td>
              <td>
                <div className="qty">
                  <button className="btn small" aria-label={`Remove one ${l.title}`} onClick={() => setQty(l.isbn, l.quantity - 1)}>−</button>
                  <span>{l.quantity}</span>
                  <button className="btn small" aria-label={`Add one ${l.title}`} onClick={() => setQty(l.isbn, l.quantity + 1)}>+</button>
                </div>
              </td>
              <td>{money(l.price * l.quantity)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr><td colSpan="3">Total</td><td><strong>{money(total)}</strong></td></tr>
        </tfoot>
      </table>
      <p className="muted small">The final total is calculated by the store when you place the order, using current prices.</p>

      {!customer ? (
        <div className="panel">
          <p>Sign in or create an account to place this order.</p>
          <button className="btn primary" onClick={() => goTo('account')}>Go to My account</button>
        </div>
      ) : (
        <div className="panel">
          <p>
            Ordering as <strong>{customer.FirstName} {customer.LastName}</strong>, shipping to{' '}
            {customer.ShipStreet}, {customer.ShipCity}, {customer.ShipState} {customer.ShipZip}.
          </p>
          <label className="field">
            <span>Payment method</span>
            <select value={method} onChange={(e) => setMethod(e.target.value)}>
              {METHODS.map((m) => <option key={m}>{m}</option>)}
            </select>
          </label>
          <button className="btn primary" disabled={busy} onClick={placeOrder}>
            {busy ? 'Placing order…' : `Place order for ${money(total)}`}
          </button>
        </div>
      )}
    </section>
  )
}
