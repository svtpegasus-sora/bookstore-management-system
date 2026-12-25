import { useEffect, useState } from 'react';
import api from '../services/api';

const NO_FILTERS = { term: '', searchType: 'order', start: '', end: '' };
const SEARCH_PARAMS = { order: 'search', book: 'book_title', author: 'author_last_name' };

const toParams = ({ term, searchType, start, end }, page, perPage) => ({
  page,
  per_page: perPage,
  ...(term.trim() && { [SEARCH_PARAMS[searchType]]: term }),
  ...(start && { start_date: start }),
  ...(end && { end_date: end }),
});

const errorMessage = (err) => {
  if (!err.response) return 'Network error. Please check your connection.';
  const message = err.response.data?.message || err.message;
  return `Failed to load orders: ${message}`;
};

const totalPrice = (order) =>
  order.OrderDetails.reduce((sum, item) => sum + (item.Price || 0) * item.Quantity, 0);

const totalQuantity = (order) => order.OrderDetails.reduce((sum, item) => sum + item.Quantity, 0);

// Holds the filters and the page, and loads the matching orders whenever one of them changes.
export const useOrders = () => {
  const [filters, setFilters] = useState(NO_FILTERS);
  const [page, setPage] = useState(1);
  const [perPage, setPerPageState] = useState(10);
  const [result, setResult] = useState({ orders: null, total: 0, totalPages: 1 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  const datesReversed = Boolean(filters.start && filters.end && filters.start > filters.end);

  useEffect(() => {
    if (datesReversed) {
      setError('The "From" date is after the "To" date.');
      setLoading(false);
      return undefined;
    }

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
  }, [filters, page, perPage, attempt, datesReversed]);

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
    retry: datesReversed ? null : () => setAttempt(attempt + 1),
  };
};
