import { useEffect, useState } from 'react'
import { ArrowLeft, CircleCheck, Coffee, LoaderCircle, Star, TriangleAlert } from 'lucide-react'
import * as api from './api'
import type { Order, Product } from './api'

type Message =
  | { kind: 'success'; text: string }
  | { kind: 'error'; text: string; incidentId: number | null }

const CUSTOMERS = [
  { value: 'member', label: 'Ada (member)' },
  { value: 'guest', label: 'Guest' },
] as const

const PAYMENTS = [
  { value: 'card', label: 'Card' },
  { value: 'gift_card', label: 'Gift card' },
] as const

function toError(error: unknown): Message {
  // Only an unexpected error in the API has an incident
  if (error instanceof api.ApiError && error.body?.incident_id) {
    return {
      kind: 'error',
      text: 'Something went wrong. Our team was notified.',
      incidentId: error.body.incident_id,
    }
  }
  return {
    kind: 'error',
    text: error instanceof Error ? error.message : String(error),
    incidentId: null,
  }
}

/** The demo app: a normal shop. Some choices hit a real bug in the backend. */
export default function Shop() {
  const [products, setProducts] = useState<Product[]>([])
  const [ratings, setRatings] = useState<Record<number, string>>({})
  const [productId, setProductId] = useState(1)
  const [customer, setCustomer] = useState<Order['customer']>('member')
  const [payment, setPayment] = useState<Order['payment']>('card')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<Message | null>(null)

  useEffect(() => {
    api.listProducts().then(setProducts, (error) => setMessage(toError(error)))
  }, [])

  async function run(action: () => Promise<void>) {
    setBusy(true)
    setMessage(null)
    try {
      await action()
    } catch (error) {
      setMessage(toError(error))
    }
    setBusy(false)
  }

  const showRating = (id: number) =>
    run(async () => {
      const { average, count } = await api.getRating(id)
      setRatings((current) => ({ ...current, [id]: `${average} from ${count} reviews` }))
    })

  const buy = () =>
    run(async () => {
      const receipt = await api.createOrder({ product_id: productId, customer, payment })
      setMessage({
        kind: 'success',
        text: `You bought ${receipt.product} for $${receipt.total}. Receipt sent to ${receipt.sent_to}.`,
      })
    })

  const selected = products.find(({ id }) => id === productId)

  return (
    <div className="shop">
      <header>
        <Coffee size={22} aria-hidden />
        <h1>Latin America Coffee Shop</h1>
        <a href="#/">
          <ArrowLeft size={14} aria-hidden /> Incident dashboard
        </a>
      </header>

      <main>
        <p>Use the shop like a customer. If something breaks, it becomes a real incident.</p>

        <ul className="shop-products">
          {products.map(({ id, name, price }) => (
            <li key={id} data-selected={id === productId}>
              <h2>{name}</h2>
              <p>${price}</p>
              <button className="shop-link" disabled={busy} onClick={() => showRating(id)}>
                <Star size={14} aria-hidden /> {ratings[id] ?? 'See rating'}
              </button>
              <button
                className="shop-button"
                aria-pressed={id === productId}
                aria-label={`Choose ${name}`}
                onClick={() => setProductId(id)}
              >
                {id === productId ? 'Chosen' : 'Choose'}
              </button>
            </li>
          ))}
        </ul>

        <form
          onSubmit={(event) => {
            event.preventDefault()
            void buy()
          }}
        >
          <Choice legend="Buy as" options={CUSTOMERS} value={customer} onChange={setCustomer} />
          <Choice legend="Pay with" options={PAYMENTS} value={payment} onChange={setPayment} />
          <button className="shop-button primary" disabled={busy || !selected}>
            {busy && <LoaderCircle size={16} className="spin" aria-hidden />}
            {selected ? `Buy ${selected.name} for $${selected.price}` : 'Buy'}
          </button>
        </form>

        <div aria-live="polite">
          {message && (
            <p className="shop-message" data-kind={message.kind}>
              {message.kind === 'success' ? (
                <CircleCheck size={18} aria-hidden />
              ) : (
                <TriangleAlert size={18} aria-hidden />
              )}
              <span>
                {message.text}{' '}
                {message.kind === 'error' && message.incidentId !== null && (
                  <a href={`#/incidents/${message.incidentId}`}>
                    See incident #{message.incidentId}
                  </a>
                )}
              </span>
            </p>
          )}
        </div>
      </main>
    </div>
  )
}

interface ChoiceProps<T extends string> {
  legend: string
  options: readonly { value: T; label: string }[]
  value: T
  onChange: (value: T) => void
}

function Choice<T extends string>({ legend, options, value, onChange }: ChoiceProps<T>) {
  return (
    <fieldset>
      <legend>{legend}</legend>
      {options.map((option) => (
        <label key={option.value}>
          <input
            type="radio"
            name={legend}
            checked={option.value === value}
            onChange={() => onChange(option.value)}
          />
          {option.label}
        </label>
      ))}
    </fieldset>
  )
}
