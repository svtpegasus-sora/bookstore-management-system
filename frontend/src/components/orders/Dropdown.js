import { useState } from 'react';

const Dropdown = ({ options, value, onChange, className }) => {
  const [open, setOpen] = useState(false);

  return (
    <div className="relative">
      <button type="button" className={className} onClick={() => setOpen(!open)}>
        {options.find((option) => option.value === value).label}
      </button>
      {open && (
        <div className="absolute right-0 z-50 mt-1 w-full bg-white rounded-md shadow-lg border border-gray-200 py-1">
          {options.map((option) => (
            <button
              key={option.value}
              className={`block w-full text-left px-4 py-2 text-sm ${value === option.value ? 'bg-blue-100' : 'hover:bg-gray-100'}`}
              onClick={() => {
                onChange(option.value);
                setOpen(false);
              }}
            >
              {option.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

export default Dropdown;
