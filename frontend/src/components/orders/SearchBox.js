import Dropdown from './Dropdown';

export const SEARCH_LABELS = { order: 'Order ID', book: 'Book Title', author: 'Author Name' };

const OPTIONS = Object.entries(SEARCH_LABELS).map(([value, label]) => ({ value, label }));

const SearchBox = ({ term, searchType, onChange }) => (
  <div className="flex flex-1 mr-2">
    <div className="mr-2">
      <Dropdown
        options={OPTIONS}
        value={searchType}
        onChange={(value) => onChange({ searchType: value })}
        className="w-40 text-left py-2 pl-3 pr-10 border border-gray-300 rounded-md"
      />
    </div>
    <input
      type="text"
      placeholder={`Search by ${SEARCH_LABELS[searchType]}`}
      className="flex-1 w-full pl-3 pr-10 py-2 border border-gray-300 rounded-md"
      value={term}
      onChange={(e) => onChange({ term: e.target.value })}
    />
  </div>
);

export default SearchBox;
