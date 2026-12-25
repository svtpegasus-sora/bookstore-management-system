const TONES = {
  error: 'border-red-300 bg-red-50 text-red-900',
  success: 'border-emerald-300 bg-emerald-50 text-emerald-900',
};

const Alert = ({ tone = 'error', action, children }) => (
  <div
    role={tone === 'error' ? 'alert' : 'status'}
    className={`mb-4 flex flex-wrap items-center justify-between gap-3 rounded-md border px-4 py-3 text-sm ${TONES[tone]}`}
  >
    <p>{children}</p>
    {action}
  </div>
);

export default Alert;
