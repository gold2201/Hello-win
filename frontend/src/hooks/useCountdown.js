/** Обратный отсчёт до момента endAt (мс, Date.now()-эпоха): возвращает секунды, 0 — время вышло. */
import { useEffect, useState } from 'react';

export default function useCountdown(endAt) {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (!endAt) return undefined;
    const tick = () => {
      setNow(Date.now());
      if (Date.now() >= endAt) clearInterval(id);
    };
    const id = setInterval(tick, 1000);
    const first = setTimeout(tick, 0); // сразу синхронизируем «сейчас»
    return () => {
      clearInterval(id);
      clearTimeout(first);
    };
  }, [endAt]);

  return endAt ? Math.max(0, Math.ceil((endAt - now) / 1000)) : 0;
}
