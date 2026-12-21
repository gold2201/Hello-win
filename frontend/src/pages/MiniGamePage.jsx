/**
 * Мини-игра «Фистилка»: 100 тапов → награда. Пока идёт таймаут (кулдаун на сервере),
 * вместо игры показывается надпись с обратным отсчётом и картинка 100_img.png.
 */
import { useCallback, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import api, { errorMessage } from '../api';
import { sounds, stage100, stage20, stage40, stage60, stage80 } from '../assets';
import Icon from '../components/Icon';
import Page, { ErrorBanner, FullScreenMessage } from '../components/Page';
import StatsHeader from '../components/StatsHeader';
import useCountdown from '../hooks/useCountdown';
import { useSound } from '../hooks/useSound';
import { useTimeouts } from '../hooks/useTimeouts';
import useUserSummary, { useLoad } from '../hooks/useUserSummary';

const TARGET = 100;
const MAX_FLOATING_TEXTS = 8;
const STAGES = [
  { from: 0, image: stage20, size: 240, color: 'bg-green-400' },
  { from: 20, image: stage40, size: 320, color: 'bg-green-700' },
  { from: 40, image: stage60, size: 400, color: 'bg-yellow-400' },
  { from: 60, image: stage80, size: 480, color: 'bg-orange-400' },
  { from: 80, image: stage100, size: 560, color: 'bg-red-500' },
];

const stageFor = (taps) => [...STAGES].reverse().find((s) => taps > s.from) ?? STAGES[0];
const formatTime = (sec) =>
  `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(sec % 60).padStart(2, '0')}`;

export default function MiniGamePage() {
  const { balance, totalSpins, refresh, apply } = useUserSummary();
  const [taps, setTaps] = useState(0);
  const [jumping, setJumping] = useState(false);
  const [texts, setTexts] = useState([]);
  const [finished, setFinished] = useState(false);
  const [error, setError] = useState('');
  const [cooldownEnd, setCooldownEnd] = useState(0);
  const textId = useRef(0);
  const later = useTimeouts();
  const tapSound = useSound(sounds.tap, { volume: 0.8 });
  const winSound = useSound(sounds.miniGameWin);
  const left = useCountdown(cooldownEnd);

  const load = useCallback(async () => {
    const data = await refresh();
    if (data.minigame_retry_after > 0) {
      setCooldownEnd(Date.now() + data.minigame_retry_after * 1000);
    }
  }, [refresh]);
  const { loading, error: loadError } = useLoad(load);
  const stage = useMemo(() => stageFor(taps), [taps]);
  const onCooldown = left > 0 && !finished;

  const claimReward = useCallback(async () => {
    try {
      const { data } = await api.post('user/minigame-reward/');
      apply(data.balance);
      setCooldownEnd(Date.now() + data.retry_after * 1000);
    } catch (err) {
      if (err.response?.status === 429) {
        setCooldownEnd(Date.now() + (err.response.data.retry_after ?? 30) * 1000);
      }
      setError(
        err.response?.status === 429
          ? 'Награда уже получена недавно — таймаут ещё идёт'
          : errorMessage(err, 'Награда не зачислена'),
      );
    }
  }, [apply]);

  const handleTap = () => {
    if (finished || onCooldown) return;
    tapSound.play();
    const next = taps + 1;
    setTaps(next);

    setJumping(true);
    later(() => setJumping(false), 300);

    const id = (textId.current += 1);
    setTexts((prev) => [
      ...prev.slice(-(MAX_FLOATING_TEXTS - 1)),
      { id, x: Math.random() * 60 + 20, y: Math.random() * 40 + 20 },
    ]);
    later(() => setTexts((prev) => prev.filter((t) => t.id !== id)), 800);

    if (next >= TARGET) {
      setFinished(true);
      winSound.play();
      claimReward();
    }
  };

  const reset = () => {
    setTaps(0);
    setFinished(false);
    setError('');
  };

  if (loading) return <FullScreenMessage>Загружаем...</FullScreenMessage>;

  return (
    <Page>
      {texts.map((t) => (
        <span key={t.id} className="tap-text" style={{ left: `${t.x}%`, top: `${t.y}%`, fontSize: 28 }}>
          FISTING!
        </span>
      ))}

      <StatsHeader balance={balance} totalSpins={totalSpins} />

      <div className="flex items-start justify-between">
        <div className="relative ml-4 h-[70vh] w-10 overflow-hidden rounded-full bg-pink-100 md:ml-8">
          <div
            className={`absolute bottom-0 left-0 h-full w-full origin-bottom transition-transform duration-300 ${stage.color}`}
            style={{ transform: `scaleY(${Math.min(1, taps / TARGET)})` }}
          />
        </div>

        <div className="flex flex-1 flex-col items-center justify-center">
          <h1 className="mb-6 text-center text-4xl font-extrabold text-pink-500">Фистилка</h1>
          <ErrorBanner>{error || loadError}</ErrorBanner>

          {finished ? (
            <div className="mt-8 text-center">
              <Icon src={stage100} alt="Победа" className="mx-auto mb-6 h-[340px] w-[340px] max-w-full object-contain" eager />
              <h2 className="mb-4 text-4xl font-bold text-pink-500">Довольны?!</h2>
              <p className="mb-2 text-2xl text-gray-700">Вы нафистили на 100 HelloCoins!</p>
              <p className="mb-6 text-lg text-gray-500">Был отвищен 100 раз</p>
              <button onClick={reset} className="btn-primary rounded-full px-12 py-4 text-2xl shadow-lg">
                Депать дальше
              </button>
            </div>
          ) : onCooldown ? (
            <div className="card mt-4 animate-fade-in-up p-8 text-center">
              <Icon src={stage100} alt="Хомяк отдыхает" className="mx-auto mb-6 h-[320px] w-[320px] max-w-full object-contain" eager />
              <h2 className="mb-2 text-3xl font-bold text-pink-500">Таймаут!</h2>
              <p className="mb-4 text-lg text-gray-600">
                Хомяк после фистинга отдыхает. Вернись, когда он восстановится:
              </p>
              <div className="mb-6 text-5xl font-extrabold tabular-nums text-pink-500">{formatTime(left)}</div>
              <div className="flex flex-wrap justify-center gap-3">
                <Link to="/slot" className="btn-primary">Покрутить слот</Link>
                <Link to="/gifts" className="btn-outline">В магазин подарков</Link>
              </div>
            </div>
          ) : (
            <>
              <p className="mb-4 text-xl text-pink-400">Фистов: {taps} / {TARGET}</p>
              <button onClick={handleTap} className="select-none focus:outline-none" style={{ touchAction: 'manipulation' }}>
                <img
                  key={stage.from}
                  src={stage.image}
                  alt="Тапалка"
                  decoding="async"
                  draggable={false}
                  style={{ width: stage.size, height: stage.size, maxWidth: '100%' }}
                  className={`object-contain ${jumping ? 'animate-jump-once' : ''}`}
                />
              </button>
            </>
          )}
        </div>
        <div className="hidden w-24 md:block" />
      </div>
    </Page>
  );
}
