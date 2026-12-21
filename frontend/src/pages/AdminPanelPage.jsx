/** Панель админа подарков: ввод ключа игрока и список подключённых игроков. */
import { useCallback, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api, { errorMessage, logout } from '../api';
import { gift, nearName } from '../assets';
import Icon from '../components/Icon';
import Modal from '../components/Modal';
import Page, { ErrorBanner, FullScreenMessage } from '../components/Page';
import { useLoad } from '../hooks/useUserSummary';

export default function AdminPanelPage() {
  const navigate = useNavigate();
  const [me, setMe] = useState(null);
  const [players, setPlayers] = useState([]);
  const [key, setKey] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [toUnlink, setToUnlink] = useState(null);

  const load = useCallback(async () => {
    const [meRes, playersRes] = await Promise.all([
      api.get('user/me/'),
      api.get('gift-admin/players/'),
    ]);
    setMe(meRes.data);
    setPlayers(playersRes.data);
  }, []);
  const { loading, error: loadError } = useLoad(load);

  const handleLink = async (e) => {
    e.preventDefault();
    if (!key.trim() || busy) return;
    setBusy(true);
    setError('');
    try {
      const { data } = await api.post('gift-admin/players/', { link_key: key });
      setPlayers((prev) => [...prev, data]);
      setKey('');
    } catch (err) {
      setError(errorMessage(err, 'Не удалось подключить игрока'));
    } finally {
      setBusy(false);
    }
  };

  const handleUnlink = async () => {
    const player = toUnlink;
    setToUnlink(null);
    try {
      await api.delete(`gift-admin/players/${player.id}/`);
      setPlayers((prev) => prev.filter((p) => p.id !== player.id));
    } catch (err) {
      setError(errorMessage(err, 'Не удалось отвязать игрока'));
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  if (loading) return <FullScreenMessage>Загружаем...</FullScreenMessage>;

  return (
    <Page variant="games" width="max-w-4xl">
      <div className="mb-8 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Icon src={nearName} alt="Логотип" className="h-14 w-14" eager />
          <div>
            <h1 className="text-3xl font-extrabold text-pink-500">Привет, {me?.username}!</h1>
            <p className="text-pink-400">Панель дарителя — готовь подарки для своих игроков</p>
          </div>
        </div>
        <button onClick={handleLogout} className="btn-outline">Выйти</button>
      </div>

      <form onSubmit={handleLink} className="card mb-8 p-6">
        <h2 className="mb-1 text-xl font-bold text-pink-500">Подключить игрока</h2>
        <p className="mb-4 text-sm text-gray-600">
          Попроси игрока прислать ключ из его профиля (вид HW-XXXX-XXXX) и вставь его сюда.
        </p>
        <div className="flex flex-wrap gap-3">
          <input
            value={key}
            onChange={(e) => setKey(e.target.value)}
            className="input max-w-xs font-bold uppercase tracking-widest"
            placeholder="HW-XXXX-XXXX"
            maxLength={40}
          />
          <button type="submit" disabled={busy || !key.trim()} className="btn-primary">
            {busy ? 'Подключаем...' : 'Подключить'}
          </button>
        </div>
        <div className="mt-3">
          <ErrorBanner>{error || loadError}</ErrorBanner>
        </div>
      </form>

      <h2 className="mb-4 text-2xl font-bold text-pink-500">Мои игроки</h2>
      {players.length === 0 ? (
        <p className="text-pink-400">Пока никого нет — вставь ключ игрока выше</p>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          {players.map((player) => (
            <div key={player.id} className="card animate-fade-in-up p-6">
              <div className="mb-4 flex items-center gap-3">
                <Icon src={gift} alt="" className="h-14 w-14" />
                <div>
                  <h3 className="text-xl font-bold text-pink-500">{player.username}</h3>
                  <p className="text-sm text-gray-500">Подарков создано: {player.gifts_count}</p>
                </div>
              </div>
              <div className="flex flex-wrap gap-3">
                <button onClick={() => navigate(`/admin-panel/players/${player.id}`)} className="btn-primary">
                  Подарки
                </button>
                <button onClick={() => setToUnlink(player)} className="btn-outline">Отвязать</button>
              </div>
            </div>
          ))}
        </div>
      )}

      {toUnlink && (
        <Modal onClose={() => setToUnlink(null)}>
          <h2 className="mb-3 text-2xl font-bold text-pink-500">Отвязать игрока?</h2>
          <p className="mb-6 text-gray-700">
            Ты потеряешь доступ к подаркам игрока «{toUnlink.username}». Уже созданные подарки
            останутся у него.
          </p>
          <div className="flex justify-center gap-4">
            <button onClick={handleUnlink} className="btn-primary font-semibold">Отвязать</button>
            <button onClick={() => setToUnlink(null)} className="rounded-xl bg-gray-200 px-6 py-2 font-semibold text-gray-700 transition hover:bg-gray-300">
              Отмена
            </button>
          </div>
        </Modal>
      )}
    </Page>
  );
}
