import { useState } from 'react';
import { Navigate } from 'react-router-dom';
import Alert from '../components/Alert';
import { useAuth } from '../contexts/AuthContext';

const LoginPage = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login, user } = useAuth();

  if (user) return <Navigate to="/orders" replace />;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    const result = await login(username, password);
    if (!result.success) {
      setError(result.message);
      setLoading(false);
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center px-4">
      <div className="card w-full max-w-sm p-6 sm:p-8">
        <p className="text-sm font-semibold text-accent">BookStore</p>
        <h1 className="mb-6 mt-1 text-xl font-semibold">Log in to manage orders</h1>

        {error && <Alert>{error}</Alert>}

        <form onSubmit={handleSubmit}>
          <label className="label" htmlFor="username">Username</label>
          <input
            id="username"
            className="field mb-4"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            autoFocus
            required
          />

          <label className="label" htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            className="field mb-6"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />

          <button type="submit" className="btn btn-primary w-full" disabled={loading}>
            {loading ? 'Logging in…' : 'Login'}
          </button>
        </form>
      </div>
    </main>
  );
};

export default LoginPage;
