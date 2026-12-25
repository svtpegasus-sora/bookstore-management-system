const SEARCH_LABELS = { order: 'Order ID', book: 'Book title', author: 'Author last name' };

const DateField = ({ label, value, onChange }) => (
  <label className="label mb-0 min-w-0">
    {label}
    <input type="date" className="field mt-1 min-w-0" value={value} onChange={(e) => onChange(e.target.value)} />
  </label>
);

const Filters = ({ filters, onChange, onClear }) => {
  const { term, searchType, start, end } = filters;

  return (
    <div role="search" className="grid grid-cols-2 items-end gap-3 p-4 sm:p-5 md:grid-cols-[11rem_1fr_9.5rem_9.5rem_auto]">
      <label className="label mb-0 max-md:col-span-2">
        Search by
        <select className="field mt-1" value={searchType} onChange={(e) => onChange({ searchType: e.target.value })}>
          {Object.entries(SEARCH_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </label>
      <label className="label mb-0 max-md:col-span-2">
        {SEARCH_LABELS[searchType]}
        <input
          type="search"
          className="field mt-1"
          placeholder={searchType === 'order' ? 'Starts with, e.g. 107020' : 'Contains'}
          value={term}
          onChange={(e) => onChange({ term: e.target.value })}
        />
      </label>
      <DateField label="From" value={start} onChange={(value) => onChange({ start: value })} />
      <DateField label="To" value={end} onChange={(value) => onChange({ end: value })} />
      <button type="button" className="btn max-md:col-span-2" onClick={onClear} disabled={!term && !start && !end}>
        Clear
      </button>
    </div>
  );
};

export default Filters;
