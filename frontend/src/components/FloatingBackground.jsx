/**
 * Декоративный фон с плавающими иконками. Позиции в процентах (адаптивно), мало узлов,
 * скрыт на узких экранах и при prefers-reduced-motion; memo — не перерисовывается с родителем.
 */
import { memo } from 'react';
import * as img from '../assets';

const PRESETS = {
  main: [
    ['coin', '8%', '6%', 'w-24', ''],
    ['spins', '30%', '4%', 'w-20', '-delay'],
    ['tasks', '60%', '3%', 'w-16', ''],
    ['cherry', '10%', '88%', 'w-16', ''],
    ['diamond', '30%', '90%', 'w-16', '-delay'],
    ['coin', '75%', '86%', 'w-24', '-delay'],
  ],
  games: [
    ['coin', '8%', '3%', 'w-24', ''],
    ['diamond', '40%', '5%', 'w-20', ''],
    ['gift', '70%', '8%', 'w-20', '-delay'],
    ['bell', '10%', '92%', 'w-16', ''],
    ['seven', '35%', '88%', 'w-16', '-delay'],
    ['nearName', '65%', '90%', 'w-16', ''],
  ],
};

function FloatingBackground({ variant = 'games' }) {
  return (
    <div
      aria-hidden="true"
      className="float-layer pointer-events-none absolute inset-0 hidden select-none md:block"
    >
      {PRESETS[variant].map(([name, top, left, size, delay], i) => (
        <img
          key={i}
          src={img[name]}
          alt=""
          loading="lazy"
          decoding="async"
          className={`absolute ${size} opacity-40 animate-float${delay}`}
          style={{ top, left }}
        />
      ))}
    </div>
  );
}

export default memo(FloatingBackground);
