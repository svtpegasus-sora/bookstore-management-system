const PER_PAGE_OPTIONS = [5, 10, 25, 50, 100];

// Up to 7 pages: all of them. Otherwise the first, the last, and the pages around the current one.
const visiblePages = (page, totalPages) => {
  const all = Array.from({ length: totalPages }, (_, index) => index + 1);
  if (totalPages <= 7) return all;
  const start = Math.max(2, Math.min(page - 1, totalPages - 3));
  return [1, ...all.slice(start - 1, start + 2 + (page <= 3 ? 1 : 0)), totalPages];
};

const Pagination = ({ page, perPage, total, totalPages, onPage, onPerPage }) => {
  const pages = visiblePages(page, totalPages);

  return (
    <div className="flex flex-wrap items-center justify-between gap-4 border-t border-stone-200 p-4 text-sm sm:px-5">
      <label className="flex items-center gap-2 text-stone-700">
        Rows per page
        <select className="field w-20" value={perPage} onChange={(e) => onPerPage(Number(e.target.value))}>
          {PER_PAGE_OPTIONS.map((option) => <option key={option}>{option}</option>)}
        </select>
      </label>

      <p className="text-stone-700" role="status">
        Showing {((page - 1) * perPage + 1).toLocaleString()} to {Math.min(page * perPage, total).toLocaleString()} of{' '}
        {total.toLocaleString()} orders
      </p>

      <nav aria-label="Pages" className="flex items-center gap-1 max-sm:w-full max-sm:justify-between">
        <button type="button" className="btn px-3" onClick={() => onPage(page - 1)} disabled={page === 1}>Previous</button>
        <span className="sm:hidden">Page {page} of {totalPages}</span>
        {pages.map((number, index) => (
          <span key={number} className="flex items-center gap-1 max-sm:hidden">
            {index > 0 && number > pages[index - 1] + 1 && <span aria-hidden="true" className="px-1">…</span>}
            <button
              type="button"
              className={`btn min-w-10 px-2 ${number === page ? 'btn-primary' : ''}`}
              aria-label={`Page ${number}`}
              aria-current={number === page ? 'page' : undefined}
              onClick={() => onPage(number)}
            >
              {number}
            </button>
          </span>
        ))}
        <button type="button" className="btn px-3" onClick={() => onPage(page + 1)} disabled={page >= totalPages}>Next</button>
      </nav>
    </div>
  );
};

export default Pagination;
