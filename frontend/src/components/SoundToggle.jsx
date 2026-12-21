/** Кнопка звука: переливающееся кольцо + смена двух картинок хомяка при переключении. */
import { memo } from 'react';
import { soundOff, soundOn } from '../assets';

function SoundToggle({ enabled, onToggle }) {
  const label = enabled ? 'Выключить звук' : 'Включить звук';
  return (
    <button
      type="button"
      onClick={onToggle}
      data-on={enabled}
      aria-pressed={enabled}
      aria-label={label}
      title={label}
      className="sound-toggle"
    >
      <span className="sound-toggle__glow" aria-hidden="true" />
      <span className="sound-toggle__inner">
        {/* key перемонтирует обёртку: картинка меняется и проигрывается «прыжок» */}
        <span key={String(enabled)} className="block h-16 w-16 animate-jump-once">
          <img
            src={enabled ? soundOn : soundOff}
            alt=""
            className="h-full w-full object-contain"
            draggable={false}
          />
        </span>
        {/* предзагрузка второй картинки, чтобы переключение не мигало */}
        <img src={enabled ? soundOff : soundOn} alt="" aria-hidden="true" className="hidden" />
      </span>
    </button>
  );
}

export default memo(SoundToggle);
