/**
 * HTTP-клиент: базовый URL из VITE_API_URL, Bearer-токен, автоматический refresh
 * access-токена при 401 (один общий запрос на все параллельные), событие auth:logout.
 */
import axios from 'axios';
import { clearTokens, getAccess, getRefresh, setTokens } from './utils/auth';

export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/';
const NGROK = { 'ngrok-skip-browser-warning': 'true' };

const api = axios.create({ baseURL: API_URL, timeout: 15000, headers: NGROK });

api.interceptors.request.use((config) => {
  const token = getAccess();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

let refreshing = null;
function refreshAccess() {
  refreshing ??= axios
    .post(`${API_URL}auth/token/refresh/`, { refresh: getRefresh() }, { headers: NGROK })
    .then(({ data }) => {
      setTokens(data.access, data.refresh);
      return data.access;
    })
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const { config, response } = error;
    if (response?.status !== 401 || !config || config.url?.includes('auth/')) {
      return Promise.reject(error);
    }
    if (!config._retried && getRefresh()) {
      config._retried = true;
      try {
        config.headers.Authorization = `Bearer ${await refreshAccess()}`;
        return api(config);
      } catch {
        /* refresh не удался — выходим ниже */
      }
    }
    clearTokens();
    window.dispatchEvent(new Event('auth:logout'));
    return Promise.reject(error);
  },
);

/** Выход: локально сбрасываем сессию сразу, refresh-токен отзываем в фоне. */
export function logout() {
  const refresh = getRefresh();
  clearTokens();
  if (refresh) api.post('auth/logout/', { refresh }).catch(() => {});
}

/** Достаёт читаемое сообщение об ошибке из ответа DRF. */
export function errorMessage(err, fallback = 'Что-то пошло не так') {
  const data = err?.response?.data;
  if (!err?.response) return 'Сетевая ошибка';
  if (typeof data?.detail === 'string') return data.detail;
  if (data && typeof data === 'object') {
    const text = Object.entries(data)
      .map(([key, value]) => `${key}: ${[].concat(value).join(', ')}`)
      .join('; ');
    if (text) return text;
  }
  return fallback;
}

export default api;
