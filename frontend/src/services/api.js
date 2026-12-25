import axios from 'axios';

// Same origin as the page. webpack-dev-server or the reverse proxy forwards /api to Flask.
// The session is an HttpOnly cookie, so no script (ours or an injected one) can read it.
const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  xsrfCookieName: 'csrf_access_token',
  xsrfHeaderName: 'X-CSRF-TOKEN',
});

export default api;
