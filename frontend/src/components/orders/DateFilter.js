import { useState } from 'react';
import { NO_DATE } from '../../hooks/useOrders';
import { formatDateFilter } from '../../utils/formatDate';

const TYPES = [['single', 'Single Date'], ['range', 'Date Range'], ['none', 'All Dates']];

const DateInput = ({ label, value, onChange }) => (
  <label className="block flex-1 text-sm font-medium text-gray-700">
    {label}
    <input
      type="date"
      className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-md"
      value={value}
      onChange={(e) => onChange(e.target.value)}
    />
  </label>
);

// Edits a draft. The filter changes only when Apply is pressed.
const DateFilter = ({ date, onChange }) => {
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState({ type: 'single', start: '', end: '' });

  const toggle = () => {
    if (!open) setDraft(date.type === 'none' ? { type: 'single', start: '', end: '' } : date);
    setOpen(!open);
  };

  const apply = () => {
    const complete = draft.type !== 'none' && draft.start && draft.end;
    onChange({ date: complete ? draft : NO_DATE });
    setOpen(false);
  };

  return (
    <div className="flex-1 relative">
      <button className="w-full text-left py-2 pl-3 pr-10 border border-gray-300 rounded-md" onClick={toggle}>
        {formatDateFilter(date) || 'All Dates'}
      </button>

      {open && (
        <div className="absolute z-50 mt-1 w-full p-4 bg-gray-100 rounded-md border-2 border-gray-500">
          <div className="flex mb-3">
            {TYPES.map(([type, label]) => (
              <button
                key={type}
                className={`flex-1 px-3 py-1 text-sm ${draft.type === type ? 'bg-blue-100 border border-blue-300' : ''}`}
                onClick={() => setDraft({ type, start: '', end: '' })}
              >
                {label}
              </button>
            ))}
          </div>

          {draft.type === 'single' && (
            <DateInput
              label="Select Date"
              value={draft.start}
              onChange={(value) => setDraft({ ...draft, start: value, end: value })}
            />
          )}
          {draft.type === 'range' && (
            <div className="flex gap-2">
              <DateInput label="Start Date" value={draft.start} onChange={(start) => setDraft({ ...draft, start })} />
              <DateInput label="End Date" value={draft.end} onChange={(end) => setDraft({ ...draft, end })} />
            </div>
          )}

          <button className="mt-3 px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600" onClick={apply}>
            Apply Filter
          </button>
        </div>
      )}
    </div>
  );
};

export default DateFilter;
