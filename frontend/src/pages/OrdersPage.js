import { useLocation } from 'react-router-dom';
import Alert from '../components/Alert';
import Filters from '../components/orders/Filters';
import OrdersTable from '../components/orders/OrdersTable';
import Pagination from '../components/orders/Pagination';
import { useOrders } from '../hooks/useOrders';

const OrdersPage = () => {
  const {
    orders, total, totalPages, loading, error, filters, page, perPage,
    setPage, setPerPage, updateFilters, clearFilters, retry,
  } = useOrders();
  const { state } = useLocation(); // set by OrderDetailPage after saving

  return (
    <>
      <h1 className="mb-4 text-2xl font-semibold">Orders</h1>

      {state?.message && <Alert tone="success">{state.message}</Alert>}

      <div className="card">
        <Filters filters={filters} onChange={updateFilters} onClear={clearFilters} />

        {error && (
          <div className="px-4 sm:px-5">
            <Alert action={retry && <button type="button" className="btn" onClick={retry}>Try again</button>}>{error}</Alert>
          </div>
        )}

        {!error && total === 0 && !loading ? (
          <div className="border-t border-stone-200 px-4 py-16 text-center" role="status">
            <p className="font-medium">No orders found</p>
            <p className="mt-1 text-sm text-stone-600">Change the search or the dates, or clear them to see all orders.</p>
            <button type="button" className="btn mt-4" onClick={clearFilters}>Clear filters</button>
          </div>
        ) : !error && (
          <>
            <OrdersTable orders={orders} loading={loading} />
            {orders && (
              <Pagination
                page={page} perPage={perPage} total={total} totalPages={totalPages}
                onPage={setPage} onPerPage={setPerPage}
              />
            )}
          </>
        )}
      </div>
    </>
  );
};

export default OrdersPage;
