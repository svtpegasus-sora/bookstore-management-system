import { useEffect, useState } from 'react';
import api from '../services/api';

export const NO_DATE = { type: 'none', start: '', end: '' };
const NO_FILTERS = { term: '', searchType: 'order', date: NO_DATE };
const SEARCH_PARAMS = { order: 'search', book: 'book_title', author: 'author_last_name' };

const toParams = ({ term, searchType, date }, page, perPage) => ({
  page,
  per_page: perPage,
  ...(term.trim() && { [SEARCH_PARAMS[searchType]]: term }),
  ...(date.type !== 'none' && { start_date: date.start, end_date: date.end }),
});

const errorMessage = (err) => {
  if (!err.response) return 'Network error. Please check your connection.';
  const message = err.response.data?.message || err.message;
  return err.response.status === 422 ? `Validation error: ${message}` : `Failed to fetch orders: ${message}`;
};

const totalPrice = (order) =>
  order.OrderDetails.reduce((sum, item) => sum + (item.Price || 0) * item.Quantity, 0);

const totalQuantity = (order) => order.OrderDetails.reduce((sum, item) => sum + item.Quantity, 0);

// Holds the filters and the page, and loads the matching orders whenever one of them changes.
export const useOrders = () => {
  const [filters, setFilters] = useState(NO_FILTERS);
  const [page, setPage] = useState(1);
  const [perPage, setPerPageState] = useState(10);
  const [result, setResult] = useState({ orders: [], total: 0, totalPages: 1 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();

    const load = async () => {
      setLoading(true);
      setError('');
      try {
        const { data } = await api.get('/orders/search', {
          params: toParams(filters, page, perPage),
          signal: controller.signal,
        });
        setResult({
          orders: data.orders.map((order) => ({ ...order, total: totalPrice(order), quantity: totalQuantity(order) })),
          total: data.count,
          totalPages: data.total_pages || 1,
        });
      } catch (err) {
        if (!controller.signal.aborted) setError(errorMessage(err));
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    };

    load();
    return () => controller.abort(); // drop the answer to an older search
  }, [filters, page, perPage]);

  // A changed filter may have fewer pages, so always start at the first one.
  const updateFilters = (changes) => {
    setFilters((current) => ({ ...current, ...changes }));
    setPage(1);
  };

  const setPerPage = (value) => {
    setPerPageState(value);
    setPage(1);
  };

  return {
    ...result, loading, error, filters, page, perPage,
    setPage, setPerPage, updateFilters,
    clearFilters: () => updateFilters(NO_FILTERS),
    dismissError: () => setError(''),
  };
};
