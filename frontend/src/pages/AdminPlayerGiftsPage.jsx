/** Подарки конкретного игрока: список созданных админом, создание, правка и удаление. */
import { useCallback, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import api, { errorMessage } from '../api';
import { gift as giftPlaceholder } from '../assets';
import GiftFormModal from '../components/GiftFormModal';
import Icon from '../components/Icon';
import Modal from '../components/Modal';
import Page, { ErrorBanner, FullScreenMessage } from '../components/Page';
import { useLoad } from '../hooks/useUserSummary';

export default function AdminPlayerGiftsPage() {
  const { playerId } = useParams();
  const navigate = useNavigate();
  const [player, setPlayer] = useState(null);
  const [gifts, setGifts] = useState([]);
  const [missing, setMissing] = useState(false);
  const [form, setForm] = useState(null); // null | { gift: объект | null }
  const [toDelete, setToDelete] = useState(null);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    try {
      const { data } = await api.get(`gift-admin/players/${playerId}/gifts/`);
      setPlayer(data.player);
      setGifts(data.gifts);
    } catch (err) {
      if (err.response?.status === 404) setMissing(true);
      else throw err;
    }
  }, [playerId]);
  const { loading, error: loadError } = useLoad(load);

  const handleSaved = (saved, isEdit) => {
    setGifts((prev) => (isEdit ? prev.map((g) => (g.id === saved.id ? saved : g)) : [saved, ...prev]));
    setForm(null);
  };

  const handleDelete = async () => {
    const target = toDelete;
    setToDelete(null);
    setError('');
    try {
      await api.delete(`gift-admin/gifts/${target.id}/`);
      setGifts((prev) => prev.filter((g) => g.id !== target.id));
    } catch (err) {
      setError(errorMessage(err, 'Не удалось удалить подарок'));
    }
  };

  if (loading) return <FullScreenMessage>Загружаем...</FullScreenMessage>;
  if (missing) {
    return (
      <FullScreenMessage>
        <div className="text-center">
          <p className="mb-4">Игрок не найден среди ваших подключений</p>
          <button onClick={() => navigate('/admin-panel')} className="btn-primary">К списку игроков</button>
        </div>
      </FullScreenMessage>
    );
  }

  return (
    <Page variant="games">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <button onClick={() => navigate('/admin-panel')} className="btn-outline">← Назад</button>
        <button onClick={() => setForm({ gift: null })} className="btn-primary">+ Новый подарок</button>
      </div>

      <h1 className="mb-1 text-center text-3xl font-extrabold text-pink-500">
        Подарки для {player?.username}
      </h1>
      <p className="mb-6 text-center text-pink-400">Игрок увидит их в своём магазине подарков</p>

      <ErrorBanner>{error || loadError}</ErrorBanner>

      {gifts.length === 0 ? (
        <p className="text-center text-xl text-pink-400">Пока нет подарков — создай первый</p>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {gifts.map((g) => (
            <div key={g.id} className="card relative flex animate-fade-in-up flex-col p-6">
              {!g.is_active && (
                <span className="absolute right-3 top-3 rounded-full bg-gray-200 px-3 py-1 text-xs font-bold text-gray-600">
                  {g.quantity === 0 ? 'Закончился' : 'Скрыт'}
                </span>
              )}
              <div className="mb-4 flex h-36 items-center justify-center">
                <Icon src={g.image_url || giftPlaceholder} alt={g.name} className="max-h-full max-w-full object-contain" />
              </div>
              <h2 className="text-xl font-bold text-pink-500">{g.name}</h2>
              <p className="mt-1 flex-1 text-sm text-gray-600">{g.description}</p>
              <div className="mt-3 space-y-1 text-sm">
                <p>Цена: <span className="font-semibold">{g.price} HelloCoin</span></p>
                <p>Спины для бесплатного: <span className="font-semibold">{g.required_spins}</span></p>
                <p>Осталось: <span className="font-semibold">{g.quantity}</span></p>
              </div>
              <div className="mt-4 flex gap-3">
                <button onClick={() => setForm({ gift: g })} className="btn-primary flex-1 px-3">Изменить</button>
                <button onClick={() => setToDelete(g)} className="btn-outline flex-1 px-3">Удалить</button>
              </div>
            </div>
          ))}
        </div>
      )}

      {form && (
        <GiftFormModal
          playerId={playerId}
          gift={form.gift}
          onClose={() => setForm(null)}
          onSaved={handleSaved}
        />
      )}

      {toDelete && (
        <Modal onClose={() => setToDelete(null)}>
          <h2 className="mb-3 text-2xl font-bold text-pink-500">Удалить подарок?</h2>
          <p className="mb-6 text-gray-700">«{toDelete.name}» исчезнет из магазина игрока.</p>
          <div className="flex justify-center gap-4">
            <button onClick={handleDelete} className="btn-primary font-semibold">Удалить</button>
            <button onClick={() => setToDelete(null)} className="rounded-xl bg-gray-200 px-6 py-2 font-semibold text-gray-700 transition hover:bg-gray-300">
              Отмена
            </button>
          </div>
        </Modal>
      )}
    </Page>
  );
}
