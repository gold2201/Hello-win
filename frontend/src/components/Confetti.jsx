/** Конфетти на чистом CSS; набор частиц считается один раз на монтирование. */
import { memo, useState } from 'react';

const COLORS = ['#ff69b4', '#ffd700', '#ff8c00', '#ff1493', '#00ffff'];

function Confetti({ count = 30 }) {
  const [pieces] = useState(() =>
    Array.from({ length: count }, () => ({
      left: `${Math.random() * 100}%`,
      background: COLORS[Math.floor(Math.random() * COLORS.length)],
      animationDelay: `${Math.random() * 1.5}s`,
      animationDuration: `${1.5 + Math.random() * 1.5}s`,
    })),
  );
  return (
    <div aria-hidden="true">
      {pieces.map((style, i) => (
        <div key={i} className="confetti" style={style} />
      ))}
    </div>
  );
}

export default memo(Confetti);
