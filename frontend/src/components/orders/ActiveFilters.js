import { NO_DATE } from '../../hooks/useOrders';
import { formatDateFilter } from '../../utils/formatDate';
import { SEARCH_LABELS } from './SearchBox';

const Chip = ({ children, onRemove }) => (
  <span className="mr-2 mb-1 bg-gray-100 px-2 py-1 rounded">
    {children}
    <button className="ml-1 text-gray-500 hover:text-gray-700" onClick={onRemove} aria-label="Remove filter">×</button>
  </span>
);

const ActiveFilters = ({ filters: { term, searchType, date }, onChange, onClear }) => {
  if (!term.trim() && date.type === 'none') return null;

  return (
    <div className="flex flex-wrap items-center mb-4 text-sm">
      <span className="mr-2 font-medium">Active Filters:</span>
      {term.trim() && (
        <Chip onRemove={() => onChange({ term: '' })}>{SEARCH_LABELS[searchType]}: {term}</Chip>
      )}
      {date.type !== 'none' && (
        <Chip onRemove={() => onChange({ date: NO_DATE })}>
          {date.type === 'single' ? 'Date' : 'Date Range'}: {formatDateFilter(date)}
        </Chip>
      )}
      <button className="ml-2 text-blue-500 hover:text-blue-700" onClick={onClear}>Clear All</button>
    </div>
  );
};

export default ActiveFilters;
