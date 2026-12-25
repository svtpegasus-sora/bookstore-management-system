// new Date('2023-01-02') means midnight UTC, which is still January 1 in America.
export const formatDate = (isoDate) => new Date(`${isoDate}T00:00:00`).toLocaleDateString();

export const formatDateFilter = ({ type, start, end }) => {
  if (type === 'none') return '';
  return type === 'single' ? formatDate(start) : `${formatDate(start)} - ${formatDate(end)}`;
};
