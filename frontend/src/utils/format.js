// new Date('2023-01-02') means midnight UTC, which is still January 1 in America.
export const formatDate = (isoDate) => new Date(`${isoDate}T00:00:00`).toLocaleDateString();

const money = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });
export const formatMoney = (amount) => money.format(amount);
