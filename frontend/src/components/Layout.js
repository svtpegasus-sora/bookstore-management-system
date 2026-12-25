import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

const Layout = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    try {
      await logout();
      navigate('/login');
    } catch {
      window.alert('Logout failed. Please check your connection and try again.');
    }
  };

  return (
    <>
      <header className="border-b border-stone-200 bg-white">
        <div className="mx-auto flex h-14 max-w-5xl items-center gap-3 px-4 sm:gap-8 sm:px-6">
          <span className="font-semibold text-accent">BookStore</span>
          <nav aria-label="Main" className="flex h-full">
            <NavLink
              to="/orders"
              className={({ isActive }) =>
                `flex items-center border-b-2 px-1 text-sm font-medium ${
                  isActive ? 'border-accent text-stone-900' : 'border-transparent text-stone-600 hover:text-stone-900'
                }`}
            >
              Orders
            </NavLink>
          </nav>
          <div className="ml-auto flex items-center gap-3 text-sm">
            <span className="text-stone-700">
              <span className="max-sm:sr-only">{user.username}</span>
              <span className="ml-2 rounded bg-accent-soft px-2 py-0.5 text-xs font-medium text-accent-strong">
                {user.role === 'admin' ? 'Admin' : 'Staff'}
              </span>
            </span>
            <button type="button" onClick={handleLogout} className="btn h-9 px-3">Logout</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-6 sm:px-6 sm:py-8">
        <Outlet />
      </main>
    </>
  );
};

export default Layout;
