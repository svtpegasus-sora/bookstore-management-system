import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import Alert from '../components/Alert';
import { useAuth } from '../contexts/AuthContext';
import api from '../services/api';
import { formatDate, formatMoney } from '../utils/format';

const titleOf = (item) => item.Book?.Title || 'Unknown book';

const QuantityField = ({ item, onChange }) => (
  <div className="flex w-fit">
    <button
      type="button"
      className="btn rounded-r-none px-3"
      onClick={() => onChange(item.Quantity - 1)}
      disabled={item.Quantity <= 1}
      aria-label={`One less of ${titleOf(item)}`}
    >
      −
    </button>
    <input
      type="number"
      min="1"
      className="field w-16 rounded-none border-x-0 px-1 text-center"
      value={item.Quantity}
      onChange={(e) => onChange(Number(e.target.value))}
      aria-label={`Quantity of ${titleOf(item)}`}
    />
    <button
      type="button"
      className="btn rounded-l-none px-3"
      onClick={() => onChange(item.Quantity + 1)}
      aria-label={`One more of ${titleOf(item)}`}
    >
      +
    </button>
  </div>
);

const OrderDetailPage = () => {
  const { orderId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const canEdit = user.role === 'admin'; // the API enforces this too
  const url = `/orders/${encodeURIComponent(orderId)}`;

  const [order, setOrder] = useState(null);
  const [items, setItems] = useState([]);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const [itemToRemove, setItemToRemove] = useState(null);
  const dialog = useRef(null);

  const load = async () => {
    setError('');
    try {
      const response = await api.get(url);
      setOrder(response.data.order);
      setItems(response.data.order.OrderDetails);
    } catch (err) {
      setError(err.response?.status === 404 ? 'This order does not exist.' : 'Failed to load the order.');
    }
  };

  useEffect(() => {
    load();
  }, [url]);

  const setQuantity = (itemId, quantity) => {
    if (!Number.isInteger(quantity) || quantity < 1) return;
    setItems(items.map((item) => (item.ItemID === itemId ? { ...item, Quantity: quantity } : item)));
  };

  const askToRemove = (item) => {
    setItemToRemove(item);
    dialog.current.showModal();
  };

  // The buttons of the dialog close it and set returnValue. Escape leaves it empty.
  const handleDialogClose = () => {
    if (dialog.current.returnValue === 'remove') {
      setItems(items.filter((item) => item.ItemID !== itemToRemove.ItemID));
    }
    dialog.current.returnValue = '';
  };

  const save = async () => {
    setSaving(true);
    setError('');
    try {
      if (items.length === 0) {
        await api.delete(url);
      } else {
        await api.put(url, { items: items.map(({ ItemID, ISBN, Quantity }) => ({ ItemID, ISBN, Quantity })) });
      }
      const message = `Order ${orderId} was ${items.length === 0 ? 'deleted' : 'saved'}.`;
      navigate('/orders', { state: { message } });
    } catch (err) {
      setError(`Failed to save: ${err.response?.data?.message || 'please check your connection'}`);
      setSaving(false);
    }
  };

  const total = items.reduce((sum, item) => sum + (item.Price || 0) * item.Quantity, 0);
  const changed = order && items !== order.OrderDetails;

  return (
    <>
      <Link to="/orders" className="link text-sm">← Back to orders</Link>
      <h1 className="mb-1 mt-3 text-2xl font-semibold break-all">Order {orderId}</h1>
      <p className="mb-4 min-h-6 text-stone-600">{order && `Sold on ${formatDate(order.SaleDate)}`}</p>

      {error && (
        <Alert action={!order && <button type="button" className="btn" onClick={load}>Try again</button>}>{error}</Alert>
      )}

      {!order && !error && (
        <div className="card p-5" role="status">
          <span className="sr-only">Loading order…</span>
          {[1, 2, 3].map((row) => (
            <div key={row} className="mb-4 h-5 animate-pulse rounded bg-stone-200 last:mb-0 motion-reduce:animate-none" />
          ))}
        </div>
      )}

      {/* Without a loaded order there must be no Save button: saving an empty list deletes the order. */}
      {order && (
        <div className="card">
          {items.length === 0 ? (
            <p className="px-5 py-12 text-center text-stone-700">No items left. Saving will delete this order.</p>
          ) : (
            <ul className="divide-y divide-stone-200" aria-label="Items">
              {items.map((item) => (
                <li key={item.ItemID} className="flex flex-wrap items-center gap-x-6 gap-y-3 p-4 sm:px-5">
                  <div className="min-w-0 grow basis-full sm:basis-60">
                    <p className="font-medium">{titleOf(item)}</p>
                    <p className="text-sm text-stone-600">
                      {item.Book?.Author?.FullName || 'Unknown author'}
                      {item.Price !== null && ` · ${formatMoney(item.Price)} each`}
                    </p>
                  </div>
                  {canEdit
                    ? <QuantityField item={item} onChange={(quantity) => setQuantity(item.ItemID, quantity)} />
                    : <p className="text-sm text-stone-700">Quantity {item.Quantity}</p>}
                  <p className="ml-auto min-w-20 text-right font-medium tabular-nums">
                    {formatMoney((item.Price || 0) * item.Quantity)}
                  </p>
                  {canEdit && (
                    <button
                      type="button"
                      className="h-10 text-sm font-medium text-red-700 underline underline-offset-2 hover:text-red-900"
                      onClick={() => askToRemove(item)}
                      aria-label={`Remove ${titleOf(item)}`}
                    >
                      Remove
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}

          <div className="flex items-center justify-between border-t border-stone-200 p-4 text-lg font-semibold sm:px-5">
            <span>Total</span>
            <span className="tabular-nums">{formatMoney(total)}</span>
          </div>

          {canEdit && (
            <div className="flex justify-end gap-3 border-t border-stone-200 p-4 sm:px-5">
              <button type="button" className="btn" onClick={() => setItems(order.OrderDetails)} disabled={!changed || saving}>
                Undo changes
              </button>
              <button
                type="button"
                className={`btn ${items.length === 0 ? 'btn-danger' : 'btn-primary'}`}
                onClick={save}
                disabled={!changed || saving}
              >
                {saving ? 'Saving…' : items.length === 0 ? 'Delete order' : 'Save changes'}
              </button>
            </div>
          )}
        </div>
      )}

      <dialog
        ref={dialog}
        onClose={handleDialogClose}
        aria-labelledby="remove-title"
        className="m-auto w-full max-w-md rounded-lg p-6 backdrop:bg-black/50 max-sm:max-w-[calc(100%-2rem)]"
      >
        <form method="dialog">
          <h2 id="remove-title" className="text-lg font-semibold">Remove this item?</h2>
          <p className="mb-6 mt-2 text-stone-700">
            {itemToRemove && titleOf(itemToRemove)} will be taken off the order once you save.
          </p>
          <div className="flex justify-end gap-3">
            <button className="btn" value="cancel">Cancel</button>
            <button className="btn btn-danger" value="remove">Remove item</button>
          </div>
        </form>
      </dialog>
    </>
  );
};

export default OrderDetailPage;
