/** Лёгкая загрузка баланса и спинов (/user/me/) с обновлением вручную. */
import { useCallback, useEffect, useState } from 'react';
import api from '../api';

export default function useUserSummary() {
  const [summary, setSummary] = useState({ balance: 0, totalSpins: 0 });
  const refresh = useCallback(async () => {
    const { data } = await api.get('user/me/');
    setSummary({ balance: data.balance, totalSpins: data.total_spins, username: data.username });
    return data;
  }, []);
  const apply = useCallback((balance, totalSpins) => {
    setSummary((prev) => ({ ...prev, balance, totalSpins: totalSpins ?? prev.totalSpins }));
  }, []);
  return { ...summary, refresh, apply };
}

/** Запускает загрузку при монтировании; возвращает {loading, error}. */
export function useLoad(loader) {
  const [state, setState] = useState({ loading: true, error: '' });
  useEffect(() => {
    let alive = true;
    loader()
      .then(() => alive && setState({ loading: false, error: '' }))
      .catch((err) => {
        if (alive && err?.response?.status !== 401) {
          setState({ loading: false, error: 'Не удалось загрузить данные' });
        }
      });
    return () => {
      alive = false;
    };
  }, [loader]);
  return state;
}
