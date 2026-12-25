/** Страница входа: после входа игрок идёт в профиль, админ подарков — в свою панель. */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api';
import AuthForm from '../components/AuthForm';
import PasswordField from '../components/PasswordField';
import { homeFor, setSession } from '../utils/auth';

export default function LoginPage() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const { data } = await api.post('auth/login/', { username, password });
      setSession({ access: data.access, refresh: data.refresh, role: data.user.role });
      navigate(homeFor(data.user.role));
    } catch (err) {
      setError(
        err.response
          ? err.response.status === 429
            ? 'Слишком много попыток, подожди минуту'
            : 'Неверный логин или пароль'
          : 'Сетевая ошибка',
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthForm
      title="Вход"
      error={error}
      loading={loading}
      submitLabel="Войти"
      loadingLabel="Входим..."
      onSubmit={handleSubmit}
      footer={{ text: 'Нет аккаунта?', to: '/register', link: 'Зарегистрироваться' }}
    >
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
        autoComplete="current-password"
      />
    </AuthForm>
  );
}
