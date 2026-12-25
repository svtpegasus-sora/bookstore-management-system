import { Link } from 'react-router-dom';
import { formatDate } from '../../utils/formatDate';

const COLUMNS = ['Order ID', 'Items', 'Date', 'Total Price', 'Order Details'];
const CELL = 'px-6 py-4 whitespace-nowrap text-sm text-gray-900';

const OrdersTable = ({ orders }) => (
  <div className="overflow-x-auto">
    <table className="min-w-full">
      <thead className="bg-gray-50">
        <tr>
          {COLUMNS.map((column) => (
            <th key={column} className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              {column}
            </th>
          ))}
        </tr>
      </thead>
      <tbody className="bg-white divide-y divide-gray-200">
        {orders.map((order) => (
          <tr key={order.OrderID}>
            <td className={CELL}>{order.OrderID}</td>
            <td className={CELL}>{order.quantity}</td>
            <td className={CELL}>{formatDate(order.SaleDate)}</td>
            <td className={CELL}>${order.total.toFixed(2)}</td>
            <td className={CELL}>
              <Link to={`/orders/${encodeURIComponent(order.OrderID)}`} className="text-blue-500 hover:text-blue-700">
                View
              </Link>
            </td>
          </tr>
        ))}
        {orders.length === 0 && (
          <tr>
            <td colSpan={COLUMNS.length} className="px-6 py-4 text-center text-sm text-gray-500">No orders found</td>
          </tr>
        )}
      </tbody>
    </table>
  </div>
);

export default OrdersTable;
