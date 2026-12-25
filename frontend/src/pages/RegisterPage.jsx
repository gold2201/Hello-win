/** Регистрация: выбор роли (игрок / админ подарков). */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api, { errorMessage } from '../api';
import AuthForm from '../components/AuthForm';
import PasswordField from '../components/PasswordField';
import { homeFor, setSession } from '../utils/auth';

const ROLES = [
  ['player', 'Я игрок', 'После регистрации в профиле появится твой ключ — отправь его тому, кто готовит тебе подарки.'],
  ['gift_admin', 'Я админ', 'Ты сможешь подключаться к игрокам по их ключам и создавать для них подарки.'],
];

export default function RegisterPage() {
  const [role, setRole] = useState('player');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [passwordConfirm, setPasswordConfirm] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const { data } = await api.post('auth/register/', {
        username,
        password,
        password_confirm: passwordConfirm,
        role,
      });
      setSession({ access: data.access, refresh: data.refresh, role: data.user.role });
      navigate(homeFor(data.user.role));
    } catch (err) {
      setError(errorMessage(err, 'Ошибка регистрации'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthForm
      title="Регистрация"
      error={error}
      loading={loading}
      submitLabel="Зарегистрироваться"
      loadingLabel="Создаём..."
      onSubmit={handleSubmit}
      footer={{ text: 'Уже есть аккаунт?', to: '/login', link: 'Войти' }}
    >
      <div className="mb-4">
        <div className="grid grid-cols-2 gap-2">
          {ROLES.map(([value, label]) => (
            <button
              key={value}
              type="button"
              onClick={() => setRole(value)}
              aria-pressed={role === value}
              className={`rounded-xl px-3 py-2 font-bold transition ${
                role === value
                  ? 'bg-pink-500 text-white shadow-md'
                  : 'border-2 border-pink-300 bg-white text-pink-500 hover:bg-pink-50'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        <p className="mt-2 text-sm text-pink-400">{ROLES.find(([value]) => value === role)[2]}</p>
      </div>
      <div className="mb-4">
        <label className="mb-1 block font-medium text-pink-600">Никнейм</label>
        <input
          type="text"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          className="input"
          placeholder="Главное чтобы не Кирилл Комок"
          autoComplete="username"
          required
          autoFocus
        />
      </div>
      <PasswordField
        label="Пароль"
        value={password}
        onChange={setPassword}
        placeholder="Хомяк следит за паролем"
        autoComplete="new-password"
      />
      <PasswordField
        label="Подтверждение пароля"
        value={passwordConfirm}
        onChange={setPasswordConfirm}
        placeholder="Повтори пароль"
        autoComplete="new-password"
      />
    </AuthForm>
  );
}
