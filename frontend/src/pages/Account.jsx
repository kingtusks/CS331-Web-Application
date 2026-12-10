import { useCallback, useEffect, useState } from 'react'
import { api, money } from '../api.js'
import Stars from '../components/Stars.jsx'

function SignIn({ setCustomer, notify }) {
  const [email, setEmail] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    try {
      setCustomer(await api('/customers/login', { method: 'POST', body: { email } }))
      notify('Signed in')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  return (
    <form className="panel" onSubmit={submit}>
      <h3>Sign in</h3>
      <p className="muted small">Use the email on your account. The demo has no customer passwords.</p>
      <label className="field">
        <span>Email</span>
        <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      <button className="btn primary">Sign in</button>
    </form>
  )
}

const EMPTY = {
  email: '', first_name: '', last_name: '', phone: '',
  ship_street: '', ship_city: '', ship_state: '', ship_zip: '',
  same_billing: true, bill_street: '', bill_city: '', bill_state: '', bill_zip: '',
}

function Register({ setCustomer, notify }) {
  const [form, setForm] = useState(EMPTY)
  const set = (key) => (e) =>
    setForm({ ...form, [key]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    try {
      setCustomer(await api('/customers', { method: 'POST', body: form }))
      notify('Account created. You are signed in.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  return (
    <form className="panel" onSubmit={submit}>
      <h3>Create an account</h3>
      <div className="grid2">
        <label className="field"><span>First name</span><input required value={form.first_name} onChange={set('first_name')} /></label>
        <label className="field"><span>Last name</span><input required value={form.last_name} onChange={set('last_name')} /></label>
        <label className="field"><span>Email</span><input type="email" required value={form.email} onChange={set('email')} /></label>
        <label className="field"><span>Phone (optional)</span><input value={form.phone} onChange={set('phone')} /></label>
      </div>
      <h4>Shipping address</h4>
      <div className="grid2">
        <label className="field wide"><span>Street</span><input required value={form.ship_street} onChange={set('ship_street')} /></label>
        <label className="field"><span>City</span><input required value={form.ship_city} onChange={set('ship_city')} /></label>
        <label className="field"><span>State</span><input required value={form.ship_state} onChange={set('ship_state')} /></label>
        <label className="field"><span>ZIP code</span><input required value={form.ship_zip} onChange={set('ship_zip')} /></label>
      </div>
      <label className="check">
        <input type="checkbox" checked={form.same_billing} onChange={set('same_billing')} />
        <span>Billing address is the same as shipping</span>
      </label>
      {!form.same_billing && (
        <>
          <h4>Billing address</h4>
          <div className="grid2">
            <label className="field wide"><span>Street</span><input required value={form.bill_street} onChange={set('bill_street')} /></label>
            <label className="field"><span>City</span><input required value={form.bill_city} onChange={set('bill_city')} /></label>
            <label className="field"><span>State</span><input required value={form.bill_state} onChange={set('bill_state')} /></label>
            <label className="field"><span>ZIP code</span><input required value={form.bill_zip} onChange={set('bill_zip')} /></label>
          </div>
        </>
      )}
      <button className="btn primary">Create account</button>
    </form>
  )
}

function ReviewForm({ customer, item, onDone, notify }) {
  const [rating, setRating] = useState(5)
  const [comment, setComment] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    try {
      await api('/reviews', {
        method: 'POST',
        body: { customer_id: customer.CustomerID, isbn: item.ISBN, rating: Number(rating), comment },
      })
      notify(`Review saved for ${item.Title}`)
      onDone()
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  return (
    <form className="review-form" onSubmit={submit}>
      <label className="field">
        <span>Rating (1 to 5)</span>
        <input type="number" value={rating} onChange={(e) => setRating(e.target.value)} />
      </label>
      <label className="field grow">
        <span>Comment</span>
        <input value={comment} onChange={(e) => setComment(e.target.value)} />
      </label>
      <button className="btn primary">Save review</button>
    </form>
  )
}

function Orders({ customer, notify }) {
  const [orders, setOrders] = useState(null)
  const [reviewed, setReviewed] = useState({})
  const [reviewing, setReviewing] = useState(null)

  const load = useCallback(async () => {
    try {
      const [o, r] = await Promise.all([
        api(`/customers/${customer.CustomerID}/orders`),
        api(`/customers/${customer.CustomerID}/reviews`),
      ])
      setOrders(o)
      setReviewed(Object.fromEntries(r.map((x) => [x.ISBN, x])))
    } catch (err) {
      notify(err.message, 'error')
    }
  }, [customer.CustomerID, notify])

  useEffect(() => { load() }, [load])

  if (!orders) return <p className="muted">Loading your orders…</p>
  if (orders.length === 0) return <p className="empty">You have not placed any orders yet.</p>

  return (
    <div className="orders">
      {orders.map((o) => (
        <article key={o.OrderID} className="panel order">
          <header>
            <h4>Order #{o.OrderID}</h4>
            <span className={`status ${o.ShippingStatus.toLowerCase()}`}>{o.ShippingStatus}</span>
          </header>
          <p className="muted small">
            Placed {o.OrderDate} · Paid by {o.Method} · Total {money(o.TotalAmount)}
          </p>
          <ul className="lines">
            {o.Items.map((it) => {
              const done = reviewed[it.ISBN]
              const key = `${o.OrderID}-${it.ISBN}`
              return (
                <li key={key}>
                  <div className="line-row">
                    <span>{it.Quantity} × {it.Title} at {money(it.UnitPrice)}</span>
                    {o.ShippingStatus !== 'Cancelled' && !done && (
                      <button className="link-btn" onClick={() => setReviewing(reviewing === key ? null : key)}>
                        {reviewing === key ? 'Cancel' : 'Write a review'}
                      </button>
                    )}
                    {done && <span className="muted small">You rated this {done.Rating} of 5</span>}
                  </div>
                  {reviewing === key && (
                    <ReviewForm
                      customer={customer}
                      item={{ ISBN: it.ISBN, Title: it.Title }}
                      notify={notify}
                      onDone={() => { setReviewing(null); load() }}
                    />
                  )}
                </li>
              )
            })}
          </ul>
        </article>
      ))}
    </div>
  )
}

export default function Account({ customer, setCustomer, notify }) {
  if (!customer) {
    return (
      <section className="two-col">
        <SignIn setCustomer={setCustomer} notify={notify} />
        <Register setCustomer={setCustomer} notify={notify} />
      </section>
    )
  }
  return (
    <section className="narrow">
      <div className="account-head">
        <div>
          <h2>{customer.FirstName} {customer.LastName}</h2>
          <p className="muted">{customer.Email}</p>
          <p className="small">
            Ships to {customer.ShipStreet}, {customer.ShipCity}, {customer.ShipState} {customer.ShipZip}
          </p>
        </div>
        <button className="btn" onClick={() => setCustomer(null)}>Sign out</button>
      </div>
      <h3>Order history</h3>
      <Orders customer={customer} notify={notify} />
    </section>
  )
}
