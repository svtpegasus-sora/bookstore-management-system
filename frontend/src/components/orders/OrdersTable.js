import { Link } from 'react-router-dom';
import { formatDate, formatMoney } from '../../utils/format';

const NUMBER = 'cell text-right tabular-nums';

const LoadingRows = () => Array.from({ length: 10 }, (_, row) => (
  <tr key={row}>
    <td className="cell" colSpan={4}><div className="h-5 animate-pulse rounded bg-stone-200 motion-reduce:animate-none" /></td>
  </tr>
));

// orders is null until the first answer arrives. Later answers replace the rows in place.
const OrdersTable = ({ orders, loading }) => (
  <table className="w-full text-sm" aria-busy={loading}>
    <caption className="sr-only">Orders, oldest first</caption>
    <thead className="table-head">
      <tr>
        <th scope="col" className="cell">Order ID</th>
        <th scope="col" className="cell">Date</th>
        <th scope="col" className="cell text-right">Items</th>
        <th scope="col" className="cell text-right">Total</th>
      </tr>
    </thead>
    <tbody className={`divide-y divide-stone-200 ${orders && loading ? 'opacity-60' : ''}`}>
      {!orders ? <LoadingRows /> : orders.map((order) => (
        <tr key={order.OrderID} className="hover:bg-stone-50">
          <th scope="row" className="cell break-all text-left font-normal">
            <Link to={`/orders/${encodeURIComponent(order.OrderID)}`} className="link">{order.OrderID}</Link>
          </th>
          <td className="cell whitespace-nowrap">{formatDate(order.SaleDate)}</td>
          <td className={NUMBER}>{order.quantity}</td>
          <td className={NUMBER}>{formatMoney(order.total)}</td>
        </tr>
      ))}
    </tbody>
  </table>
);

export default OrdersTable;
