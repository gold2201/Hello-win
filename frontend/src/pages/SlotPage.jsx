/**
 * Слот 4x4. Анимация вращения изолирована в SlotBoard (перерисовываются только 16 ячеек),
 * страница обновляется лишь на старте и финише спина.
 */
import { memo, useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import api, { errorMessage } from '../api';
import {
  bell, book, cherry, coin, diamond, gift, lemon, seven, sounds, spins, tasks,
} from '../assets';
import Confetti from '../components/Confetti';
import Icon from '../components/Icon';
import Page from '../components/Page';
import SoundToggle from '../components/SoundToggle';
import StatsHeader from '../components/StatsHeader';
import { useRandomSound, useSound } from '../hooks/useSound';
import { useTimeouts } from '../hooks/useTimeouts';
import { useLoad } from '../hooks/useUserSummary';
import { GRID, winTier, winningCellsFrom } from '../utils/slot';

const SYMBOL_IMAGES = { '🍒': cherry, '🍋': lemon, '🔔': bell, '💎': diamond, '7️': seven };
const SYMBOLS = Object.keys(SYMBOL_IMAGES);
const MIN_SPIN_MS = 3300;
const FRAME_MS = 100;
const DEFAULT_BETS = [5, 10, 25, 50, 100];

const RULES = [
  [cherry, 'Вишня', '2 — 0.1x, 3 — 0.4x, 4 — 1.5x'],
  [lemon, 'Лимон', '2 — 0.2x, 3 — 0.6x, 4 — 2.0x'],
  [bell, 'Колокольчик', '2 — 0.3x, 3 — 1.2x, 4 — 4.0x'],
  [diamond, 'Алмаз', '2 — 0.4x, 3 — 1.5x, 4 — 8.0x'],
  [seven, 'Семёрка', '2 — 0.7x, 3 — 2.0x, 4 — 15.0x'],
];

const randomCells = () =>
  Array.from({ length: GRID * GRID }, () => SYMBOLS[Math.floor(Math.random() * SYMBOLS.length)]);

const Cell = memo(function Cell({ symbol, highlighted }) {
  return (
    <div
      className={`flex aspect-square items-center justify-center overflow-hidden rounded-2xl shadow-inner transition-colors duration-300 ${
        highlighted ? 'bg-yellow-100 ring-4 ring-yellow-300' : 'bg-pink-50'
      }`}
    >
      <img
        src={SYMBOL_IMAGES[symbol] || symbol}
        alt={symbol}
        decoding="async"
        draggable={false}
        className="h-full w-full object-contain p-2"
      />
    </div>
  );
});

const SlotBoard = memo(function SlotBoard({ cells, spinning, winning }) {
  const [frame, setFrame] = useState(cells);
  useEffect(() => {
    if (!spinning) return undefined;
    const id = setInterval(() => setFrame(randomCells()), FRAME_MS);
    return () => clearInterval(id);
  }, [spinning]);

  const shown = spinning ? frame : cells;
  return (
    <div className="mx-auto grid max-w-lg grid-cols-4 gap-3">
      {shown.map((symbol, i) => (
        <Cell key={i} symbol={symbol} highlighted={!spinning && winning.has(i)} />
      ))}
    </div>
  );
});

export default function SlotPage() {
  const [balance, setBalance] = useState(0);
  const [totalSpins, setTotalSpins] = useState(0);
  const [bets, setBets] = useState(DEFAULT_BETS);
  const [topWins, setTopWins] = useState([]);
  const [gifts, setGifts] = useState([]);
  const [bet, setBet] = useState(DEFAULT_BETS[0]);
  const [cells, setCells] = useState(randomCells);
  const [spinning, setSpinning] = useState(false);
  const [error, setError] = useState('');
  const [winAmount, setWinAmount] = useState(null);
  const [winning, setWinning] = useState(() => new Set());
  const [confetti, setConfetti] = useState(false);
  const [bigWin, setBigWin] = useState(false);
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [showRules, setShowRules] = useState(false);
  const later = useTimeouts();

  const music = useSound(sounds.mainMusic, { volume: 0.3, loop: true });
  const spinSound = useSound(sounds.mainSpin, { volume: 0.8 });
  const playBig = useRandomSound(sounds.bigWin);
  const playMiddle = useRandomSound(sounds.middleWin);
  const playLess = useRandomSound(sounds.lessWin);

  useEffect(() => {
    if (soundEnabled) music.play({ restart: false });
    else music.stop();
  }, [soundEnabled, music]);

  const toggleSound = useCallback(() => setSoundEnabled((v) => !v), []);

  const load = useCallback(async () => {
    const [state, giftList] = await Promise.all([api.get('slot/state/'), api.get('gifts/')]);
    setBalance(state.data.balance);
    setTotalSpins(state.data.total_spins);
    setBets(state.data.bet_options);
    setTopWins(state.data.top_wins);
    setGifts(giftList.data);
  }, []);
  const { error: loadError } = useLoad(load);

  const nextGift = useMemo(
    () =>
      gifts
        .filter((g) => g.is_active && g.required_spins > totalSpins)
        .sort((a, b) => a.required_spins - b.required_spins)[0],
    [gifts, totalSpins],
  );

  const finishSpin = useCallback(
    (data, usedBet) => {
      const { cells: won, maxLength } = winningCellsFrom(data.combinations);
      setCells(data.matrix.flat());
      setWinning(won);
      setBalance(data.balance);
      setTotalSpins(data.total_spins);
      setWinAmount(data.win_amount);
      setSpinning(false);
      spinSound.stop();
      if (data.win_amount > 0) {
        setConfetti(true);
        setBigWin(maxLength === 4);
        later(() => setConfetti(false), 3000);
        setTopWins((prev) =>
          [...prev, { id: `local-${Date.now()}`, bet: usedBet, win_amount: data.win_amount, created_at: new Date().toISOString() }]
            .sort((a, b) => b.win_amount - a.win_amount)
            .slice(0, 5),
        );
      }
      if (soundEnabled) {
        const tier = winTier(data.win_amount, usedBet);
        (tier === 'bigWin' ? playBig : tier === 'middleWin' ? playMiddle : playLess)();
      }
    },
    [later, soundEnabled, spinSound, playBig, playMiddle, playLess],
  );

  const handleSpin = async () => {
    if (spinning) return;
    if (balance < bet) {
      setError('БАМЖИ, не писать');
      return;
    }
    setSpinning(true);
    setError('');
    setWinAmount(null);
    setWinning(new Set());
    setConfetti(false);
    setBigWin(false);
    if (soundEnabled) spinSound.play();

    const startedAt = Date.now();
    try {
      const { data } = await api.post('slot/spin/', { bet });
      const rest = Math.max(0, MIN_SPIN_MS - (Date.now() - startedAt));
      later(() => finishSpin(data, bet), rest);
    } catch (err) {
      setSpinning(false);
      spinSound.stop();
      setError(errorMessage(err, 'Ошибка при вращении'));
    }
  };

  const progress = nextGift ? Math.min(100, (totalSpins / nextGift.required_spins) * 100) : 0;

  return (
    <Page width="max-w-[1600px]">
      {confetti && <Confetti count={40} />}

      <StatsHeader balance={balance} totalSpins={totalSpins}>
        <SoundToggle enabled={soundEnabled} onToggle={toggleSound} />
      </StatsHeader>

      <h1 className="mb-3 text-center text-3xl font-extrabold text-pink-500">
        Испытай хомяков!
      </h1>

      {nextGift && (
        <div className="card mx-auto mb-5 max-w-lg p-4">
          <div className="mb-2 flex justify-between text-base text-pink-500">
            <span>До подарка «{nextGift.name}»</span>
            <span>{totalSpins}/{nextGift.required_spins} спинов</span>
          </div>
          <div className="h-3 w-full rounded-full bg-pink-100">
            <div className="h-3 rounded-full bg-pink-500 transition-[width] duration-500" style={{ width: `${progress}%` }} />
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[1.2fr_1.8fr_1.2fr]">
        <div className="space-y-5">
          {[
            ['/tasks', tasks, 'Закончился деп?', 'Выполни задания и получи автододеп!'],
            ['/gifts', gift, 'Накопил спины или HelloCoin?', 'Забери свой подарок!'],
          ].map(([to, icon, title, text]) => (
            <Link key={to} to={to} className="card block p-6 transition hover:-translate-y-1 hover:shadow-xl">
              <Icon src={icon} alt={title} className="mb-2 h-20 w-20" />
              <h3 className="text-xl font-bold text-pink-500">{title}</h3>
              <p className="text-base text-gray-600">{text}</p>
            </Link>
          ))}
          <div className="card p-6">
            <button onClick={() => setShowRules((v) => !v)} className="flex w-full items-center justify-between text-left">
              <span className="flex items-center gap-2 text-xl font-bold text-pink-500">
                <Icon src={book} alt="Книга" className="h-20 w-20" />
                Правила хомячьего слота
              </span>
              <span className="text-2xl text-pink-500">{showRules ? '−' : '+'}</span>
            </button>
            {showRules && (
              <div className="mt-3 space-y-2 text-base leading-relaxed text-gray-600">
                <p className="font-semibold text-pink-500">
                  ДЕПАЙ! Собирай 2, 3 или 4 одинаковых хомяка в ряд или столбец.
                </p>
                {RULES.map(([icon, name, text]) => (
                  <p key={name} className="flex items-center gap-2">
                    <Icon src={icon} alt={name} className="h-10 w-10" />: {text}
                  </p>
                ))}
                <p className="italic">Чем реже хомяк, тем жирнее хомяк!</p>
              </div>
            )}
          </div>
        </div>

        <div>
          <div className={`card mb-5 rounded-3xl border-pink-200 p-8 shadow-xl ${bigWin ? 'animate-big-win' : ''}`}>
            <SlotBoard cells={cells} spinning={spinning} winning={winning} />
            {winAmount !== null && (
              <div className="mt-5 flex animate-fade-in-up items-center justify-center gap-2 text-center text-2xl font-bold text-pink-500">
                {winAmount > 0 ? (
                  <>Выигрыш: {winAmount}<Icon src={coin} alt="Монеты" className="h-8 w-8" /></>
                ) : (
                  'Попробуй ещё раз!'
                )}
              </div>
            )}
            {(error || loadError) && <div className="mt-3 text-center text-base text-red-500">{error || loadError}</div>}
          </div>

          <div className="mb-5 flex flex-wrap justify-center gap-3">
            {bets.map((value) => (
              <button
                key={value}
                onClick={() => setBet(value)}
                disabled={spinning}
                className={`rounded-full px-6 py-2.5 text-lg font-bold transition ${
                  bet === value
                    ? 'scale-110 bg-pink-500 text-white shadow-lg'
                    : 'border-2 border-pink-300 bg-white text-pink-500 hover:bg-pink-50'
                }`}
              >
                {value}
              </button>
            ))}
          </div>

          <div className="flex justify-center">
            <button
              onClick={handleSpin}
              disabled={spinning}
              className="btn-primary inline-flex items-center justify-center gap-2 rounded-full px-12 py-4 text-2xl shadow-lg"
            >
              <Icon src={spins} alt="Спины" className="h-12 w-12" eager />
              {spinning ? 'Крутим...' : 'Крутить'}
            </button>
          </div>
        </div>

        <div>
          {topWins.length > 0 && (
            <div className="card p-6">
              <h2 className="mb-4 text-xl font-bold text-pink-500">Топ заносов!</h2>
              <div className="space-y-3">
                {topWins.map((spin) => (
                  <div key={spin.id} className="flex items-center justify-between text-base">
                    <span className="text-gray-600">Ставка: {spin.bet}</span>
                    <span className="flex items-center gap-1 font-semibold text-pink-500">
                      +{spin.win_amount}
                      <Icon src={coin} alt="Монеты" className="h-12 w-12" />
                    </span>
                    <span className="text-gray-400">{new Date(spin.created_at).toLocaleTimeString('ru-RU')}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </Page>
  );
}
