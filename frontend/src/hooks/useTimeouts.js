/** Таймеры, которые гарантированно очищаются при размонтировании компонента. */
import { useCallback, useEffect, useRef } from 'react';

export function useTimeouts() {
  const ids = useRef(new Set());
  useEffect(() => {
    const set = ids.current;
    return () => set.forEach(clearTimeout);
  }, []);
  return useCallback((fn, ms) => {
    const id = setTimeout(() => {
      ids.current.delete(id);
      fn();
    }, ms);
    ids.current.add(id);
    return id;
  }, []);
}
