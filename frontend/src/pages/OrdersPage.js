import ActiveFilters from '../components/orders/ActiveFilters';
import DateFilter from '../components/orders/DateFilter';
import Dropdown from '../components/orders/Dropdown';
import OrdersTable from '../components/orders/OrdersTable';
import Pagination from '../components/orders/Pagination';
import SearchBox from '../components/orders/SearchBox';
import { useOrders } from '../hooks/useOrders';

const PER_PAGE_OPTIONS = [5, 10, 25, 50, 100].map((value) => ({ value, label: `${value} per page` }));

const OrdersPage = () => {
  const {
    orders, total, totalPages, loading, error, filters, page, perPage,
    setPage, setPerPage, updateFilters, clearFilters, dismissError,
  } = useOrders();

  return (
    <div>
      <h1 className="text-2xl font-semibold mb-6">Orders</h1>

      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex mb-4">
          <SearchBox term={filters.term} searchType={filters.searchType} onChange={updateFilters} />
          <DateFilter date={filters.date} onChange={updateFilters} />
        </div>

        <ActiveFilters filters={filters} onChange={updateFilters} onClear={clearFilters} />

        {error && (
          <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-4" role="alert">
            <span>{error}</span>
            <button className="float-right" onClick={dismissError} aria-label="Dismiss">&times;</button>
          </div>
        )}

        <div className="flex justify-end mb-2">
          <Dropdown
            options={PER_PAGE_OPTIONS}
            value={perPage}
            onChange={setPerPage}
            className="w-36 rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-sm font-medium text-gray-700 hover:bg-gray-50"
          />
        </div>

        {loading ? <div className="text-center py-4">Loading orders...</div> : <OrdersTable orders={orders} />}

        <Pagination page={page} perPage={perPage} total={total} totalPages={totalPages} onChange={setPage} />
      </div>
    </div>
  );
};

export default OrdersPage;
