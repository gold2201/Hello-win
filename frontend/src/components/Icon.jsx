/** Картинка с ленивой загрузкой и асинхронным декодированием. */
import { memo } from 'react';

function Icon({ src, alt = '', className = '', eager = false }) {
  return (
    <img
      src={src}
      alt={alt}
      className={className}
      loading={eager ? 'eager' : 'lazy'}
      decoding="async"
      draggable={false}
    />
  );
}

export default memo(Icon);
