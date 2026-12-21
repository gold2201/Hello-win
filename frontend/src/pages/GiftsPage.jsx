/** Магазин подарков: сортировка, покупка за монеты или за спины, подтверждение в модалке. */
import { useCallback, useMemo, useState } from 'react';
import api, { errorMessage } from '../api';
import { poorImage, soundOn as placeholder, sounds } from '../assets';
import Confetti from '../components/Confetti';
import Icon from '../components/Icon';
import Modal from '../components/Modal';
import Page, { ErrorBanner, FullScreenMessage } from '../components/Page';
import StatsHeader from '../components/StatsHeader';
import { useSound } from '../hooks/useSound';
import { useTimeouts } from '../hooks/useTimeouts';
import useUserSummary, { useLoad } from '../hooks/useUserSummary';

const SORTS = [
  ['default', 'По умолчанию'],
  ['price_asc', 'Дешевле'],
  ['price_desc', 'Дороже'],
  ['spins_asc', 'Меньше спинов'],
  ['spins_desc', 'Больше спинов'],
];
const COMPARATORS = {
  price_asc: (a, b) => a.price - b.price,
  price_desc: (a, b) => b.price - a.price,
  spins_asc: (a, b) => a.required_spins - b.required_spins,
  spins_desc: (a, b) => b.required_spins - a.required_spins,
};

export default function GiftsPage() {
  const { balance, totalSpins, refresh } = useUserSummary();
  const [gifts, setGifts] = useState([]);
  const [error, setError] = useState('');
  const [modal, setModal] = useState(null);
  const [sortBy, setSortBy] = useState('default');
  const [confetti, setConfetti] = useState(false);
  const [busy, setBusy] = useState(false);
  const later = useTimeouts();
  const success = useSound(sounds.paymentSuccess);
  const reject = useSound(sounds.paymentReject);

  const loadGifts = useCallback(async () => {
    const { data } = await api.get('gifts/');
    setGifts(data);
  }, []);
  const load = useCallback(() => Promise.all([refresh(), loadGifts()]), [refresh, loadGifts]);
  const { loading, error: loadError } = useLoad(load);

  const sorted = useMemo(
    () => (COMPARATORS[sortBy] ? [...gifts].sort(COMPARATORS[sortBy]) : gifts),
    [gifts, sortBy],
  );
  const topExpensive = useMemo(
    () => new Set([...gifts].sort((a, b) => b.price - a.price).slice(0, 3).map((g) => g.id)),
    [gifts],
  );

  const openConfirm = (gift, paymentType) => {
    const poor =
      paymentType === 'currency' ? balance < gift.price : totalSpins < gift.required_spins;
    if (poor) {
      reject.play();
      setModal({ type: 'poor' });
    } else {
      setModal({ type: 'confirm', gift, paymentType });
    }
  };

  const closeModal = useCallback(() => setModal(null), []);

  const handlePurchase = async () => {
    if (modal?.type !== 'confirm' || busy) return;
    const { gift, paymentType } = modal;
    setBusy(true);
    setError('');
    try {
      await api.post(`gifts/${gift.id}/buy/`, { payment_type: paymentType });
      success.play();
      setConfetti(true);
      later(() => setConfetti(false), 3000);
      setModal({ type: 'success', message: 'Подарок передан хомяку' });
      await load();
    } catch (err) {
      reject.play();
      setModal(null);
      setError(errorMessage(err, 'Ошибка при покупке'));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <FullScreenMessage>Загружаем...</FullScreenMessage>;

  return (
    <Page>
      {confetti && <Confetti count={50} />}
      <StatsHeader balance={balance} totalSpins={totalSpins} />
      <h1 className="mb-4 text-center text-3xl font-extrabold text-pink-500">Магазин подарков</h1>

      <div className="mb-6 flex flex-wrap justify-center gap-2">
        {SORTS.map(([key, label]) => (
          <button
            key={key}
            onClick={() => setSortBy(key)}
            className={`rounded-full px-4 py-2 text-sm font-semibold ${
              sortBy === key ? 'bg-pink-500 text-white' : 'border-2 border-pink-300 bg-white text-pink-500'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <ErrorBanner>{error || loadError}</ErrorBanner>

      {sorted.length === 0 ? (
        <p className="text-center text-xl text-pink-400">Ваш админ пока не добавил подарки</p>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {sorted.map((gift) => {
            const soldOut = gift.quantity === 0;
            return (
              <div key={gift.id} className={`card relative flex animate-fade-in-up flex-col p-6 ${soldOut ? 'grayscale' : ''}`}>
                {topExpensive.has(gift.id) && gift.price > 0 && (
                  <div className="absolute right-3 top-3 rounded-full bg-gradient-to-r from-pink-500 to-purple-500 px-3 py-1 text-xs font-bold text-white shadow-lg">
                    ✨ Особый подарок
                  </div>
                )}
                {soldOut && (
                  <div className="absolute inset-0 z-10 flex items-center justify-center rounded-2xl bg-white/50">
                    <span className="-rotate-12 rounded-xl bg-white/80 px-4 py-2 text-3xl font-extrabold text-red-500">
                      Продано
                    </span>
                  </div>
                )}
                <div className="mb-4 flex h-40 w-full items-center justify-center">
                  <Icon src={gift.image_url || placeholder} alt={gift.name} className="max-h-full max-w-full object-contain" />
                </div>
                <h2 className="text-xl font-bold text-pink-500">{gift.name}</h2>
                <p className="mt-1 flex-1 text-sm text-gray-600">{gift.description}</p>
                <div className="mt-4 space-y-2 text-sm">
                  <p>Цена: <span className="font-semibold">{gift.price} HelloCoin</span></p>
                  <p>Спины для бесплатного: <span className="font-semibold">{gift.required_spins}</span></p>
                  <p>Осталось: <span className="font-semibold">{gift.quantity}</span></p>
                </div>
                {!soldOut && (
                  <div className="mt-4 space-y-2">
                    <button onClick={() => openConfirm(gift, 'currency')} className="btn-primary w-full py-2 font-semibold">
                      Купить за HelloCoin
                    </button>
                    <button
                      onClick={() => openConfirm(gift, 'spins')}
                      className="w-full rounded-xl border-2 border-pink-300 bg-white py-2 font-semibold text-pink-500 transition hover:bg-pink-50"
                    >
                      Получить за спины
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {modal && (
        <Modal onClose={closeModal}>
          {modal.type === 'poor' && (
            <>
              <Icon src={poorImage} alt="Нет денег" className="mx-auto mb-4 h-[120px] w-[120px]" />
              <h2 className="mb-2 text-2xl font-bold text-pink-500">Депай, депай квартиру сука</h2>
              <button onClick={closeModal} className="btn-primary font-semibold">Депнуть хату</button>
            </>
          )}
          {modal.type === 'confirm' && (
            <>
              <h2 className="mb-4 text-2xl font-bold text-pink-500">Подтверждение</h2>
              <p className="mb-6 text-gray-700">
                {modal.paymentType === 'currency'
                  ? `Купить «${modal.gift.name}» за ${modal.gift.price} HelloCoin?`
                  : `Получить «${modal.gift.name}» за спины?`}
              </p>
              <div className="flex justify-center gap-4">
                <button onClick={handlePurchase} disabled={busy} className="btn-primary font-semibold">Да</button>
                <button onClick={closeModal} className="rounded-xl bg-gray-200 px-6 py-2 font-semibold text-gray-700 transition hover:bg-gray-300">
                  Отмена
                </button>
              </div>
            </>
          )}
          {modal.type === 'success' && (
            <>
              <h2 className="mb-4 text-2xl font-bold text-pink-500">Ты просто босс, просто начальник!</h2>
              <p className="mb-6 text-gray-700">{modal.message}</p>
              <button onClick={closeModal} className="btn-primary font-semibold">Депать дальше</button>
            </>
          )}
        </Modal>
      )}
    </Page>
  );
}
