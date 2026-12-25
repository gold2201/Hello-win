/** Хуки звука: Audio создаётся лениво при первом воспроизведении (без предзагрузки всех mp3). */
import { useCallback, useEffect, useMemo, useRef } from 'react';

const make = (src, volume, loop = false) => {
  const audio = new Audio(src);
  audio.volume = volume;
  audio.loop = loop;
  return audio;
};

export function useSound(src, { volume = 1, loop = false } = {}) {
  const ref = useRef(null);
  useEffect(
    () => () => {
      ref.current?.pause();
      ref.current = null;
    },
    [src],
  );
  const play = useCallback(
    ({ restart = true } = {}) => {
      ref.current ??= make(src, volume, loop);
      if (restart) ref.current.currentTime = 0;
      ref.current.play().catch(() => {});
    },
    [src, volume, loop],
  );
  const stop = useCallback(() => ref.current?.pause(), []);
  return useMemo(() => ({ play, stop }), [play, stop]);
}

/** Случайный звук из стабильного (объявленного вне компонента) массива. */
export function useRandomSound(sources, volume = 1) {
  const cache = useRef({});
  useEffect(() => {
    const sounds = cache.current;
    return () => Object.values(sounds).forEach((audio) => audio.pause());
  }, []);
  return useCallback(() => {
    const i = Math.floor(Math.random() * sources.length);
    cache.current[i] ??= make(sources[i], volume);
    cache.current[i].currentTime = 0;
    cache.current[i].play().catch(() => {});
  }, [sources, volume]);
}
