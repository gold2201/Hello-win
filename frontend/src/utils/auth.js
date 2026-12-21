/** Хранилище JWT-токенов и роли пользователя (localStorage с защитой от недоступного хранилища). */
const ACCESS = 'access_token';
const REFRESH = 'refresh_token';
const ROLE = 'user_role';

const read = (key) => {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
};

export const getAccess = () => read(ACCESS);
export const getRefresh = () => read(REFRESH);
/** Старые сессии (до появления ролей) были игроками. */
export const getRole = () => read(ROLE) || 'player';
export const isAuthenticated = () => Boolean(getAccess() || getRefresh());

/** Главная страница пользователя по роли. */
export const homeFor = (role) => (role === 'gift_admin' ? '/admin-panel' : '/profile');

export function setTokens(access, refresh) {
  try {
    if (access) localStorage.setItem(ACCESS, access);
    if (refresh) localStorage.setItem(REFRESH, refresh);
  } catch {
    /* хранилище недоступно */
  }
}

export function setSession({ access, refresh, role }) {
  setTokens(access, refresh);
  try {
    if (role) localStorage.setItem(ROLE, role);
  } catch {
    /* хранилище недоступно */
  }
}

export function clearTokens() {
  try {
    localStorage.removeItem(ACCESS);
    localStorage.removeItem(REFRESH);
    localStorage.removeItem(ROLE);
  } catch {
    /* хранилище недоступно */
  }
}
