const PageButton = ({ active, children, ...props }) => (
  <button
    className={`px-3 py-1 border rounded disabled:bg-gray-100 disabled:text-gray-400 disabled:cursor-not-allowed ${
      active ? 'bg-blue-500 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'
    }`}
    {...props}
  >
    {children}
  </button>
);

// Up to 7 pages: all of them. Otherwise 5 pages around the current one.
const visiblePages = (page, totalPages) => {
  const size = totalPages <= 7 ? totalPages : 5;
  const first = totalPages <= 7 ? 1 : Math.max(1, Math.min(page - 2, totalPages - size + 1));
  return Array.from({ length: size }, (_, index) => first + index);
};

const Pagination = ({ page, perPage, total, totalPages, onChange }) => {
  const pages = visiblePages(page, totalPages);
  const [first, last] = [pages[0], pages[pages.length - 1]];

  return (
    <div className="flex items-center justify-between mt-6">
      <div className="text-sm text-gray-500">
        {total > 0
          ? `Showing ${(page - 1) * perPage + 1} to ${Math.min(page * perPage, total)} of ${total} results`
          : 'No results found'}
      </div>
      <div className="flex space-x-1">
        <PageButton onClick={() => onChange(page - 1)} disabled={page === 1} aria-label="Previous page">&lt;</PageButton>
        {first > 1 && <PageButton onClick={() => onChange(1)}>1</PageButton>}
        {first > 2 && (
          <PageButton onClick={() => onChange(Math.max(1, page - 5))} title="Jump 5 pages back">...</PageButton>
        )}
        {pages.map((number) => (
          <PageButton key={number} active={number === page} onClick={() => onChange(number)}>{number}</PageButton>
        ))}
        {last < totalPages - 1 && (
          <PageButton onClick={() => onChange(Math.min(totalPages, page + 5))} title="Jump 5 pages forward">...</PageButton>
        )}
        {last < totalPages && <PageButton onClick={() => onChange(totalPages)}>{totalPages}</PageButton>}
        <PageButton onClick={() => onChange(page + 1)} disabled={page >= totalPages} aria-label="Next page">&gt;</PageButton>
      </div>
    </div>
  );
};

export default Pagination;
