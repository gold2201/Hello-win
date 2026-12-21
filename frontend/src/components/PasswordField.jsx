/** Поле пароля с кнопкой показать/скрыть. */
import { useState } from 'react';
import { hidePassword, showPassword } from '../assets';
import Icon from './Icon';

export default function PasswordField({ label, value, onChange, placeholder, autoComplete }) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="mb-4">
      <label className="mb-1 block font-medium text-pink-600">{label}</label>
      <div className="relative">
        <input
          type={visible ? 'text' : 'password'}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="input pr-12"
          placeholder={placeholder}
          autoComplete={autoComplete}
          required
        />
        <button
          type="button"
          onClick={() => setVisible((v) => !v)}
          className="absolute right-3 top-1/2 -translate-y-1/2"
          aria-label={visible ? 'Скрыть пароль' : 'Показать пароль'}
        >
          <Icon src={visible ? hidePassword : showPassword} className="h-10 w-10" />
        </button>
      </div>
    </div>
  );
}
