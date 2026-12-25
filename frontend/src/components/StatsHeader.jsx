/** Шапка игровых страниц: «Назад» + баланс + спины (+ дополнительные элементы справа). */
import { memo } from 'react';
import { useNavigate } from 'react-router-dom';
import { coin, spins } from '../assets';
import Icon from './Icon';

function Stat({ icon, value, label }) {
  return (
    <div className="flex items-center gap-2 rounded-2xl bg-white/70 px-5 py-2 text-center">
      <Icon src={icon} alt={label} className="h-12 w-12" eager />
      <div>
        <div className="text-2xl font-bold text-pink-500">{value}</div>
        <div className="text-pink-400">{label}</div>
      </div>
    </div>
  );
}

function StatsHeader({ balance, totalSpins, children }) {
  const navigate = useNavigate();
  return (
    <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
      <button onClick={() => navigate('/profile')} className="btn-outline">
        ← Назад
      </button>
      <div className="flex flex-wrap items-center gap-4">
        <Stat icon={coin} value={balance} label="HelloCoin" />
        <Stat icon={spins} value={totalSpins} label="Спины" />
        {children}
      </div>
    </div>
  );
}

export default memo(StatsHeader);
