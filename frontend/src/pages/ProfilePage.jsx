/** Профиль игрока: баланс, ключ дарителя, подключённые админы, игры и история спинов. */
import { useCallback, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import api, { errorMessage, logout } from '../api';
import { coin, gift, nearName, spins, stage20, tasks } from '../assets';
import Icon from '../components/Icon';
import Modal from '../components/Modal';
import Page, { ErrorBanner, FullScreenMessage } from '../components/Page';
import { useTimeouts } from '../hooks/useTimeouts';
import { useLoad } from '../hooks/useUserSummary';

const PAGE_SIZE = 7;

const NAV = [
  { to: '/slot', icon: spins, label: 'Депать' },
  { to: '/gifts', icon: gift, label: 'Магазин подарков' },
  { to: '/tasks', icon: tasks, label: 'Бесплатные додепы' },
];

function Pagination({ page, total, onChange }) {
  const pages = useMemo(() => Array.from({ length: total }, (_, i) => i + 1), [total]);
  const nav = 'rounded-full border border-pink-300 px-3 py-1 text-pink-500 transition hover:bg-pink-50 disabled:opacity-50';
  return (
    <div className="mt-4 flex justify-center gap-2">
      <button onClick={() => onChange(page - 1)} disabled={page === 1} className={nav}>←</button>
      {pages.map((p) => (
        <button
          key={p}
          onClick={() => onChange(p)}
          className={`rounded-full px-3 py-1 font-semibold transition ${
            p === page ? 'bg-pink-500 text-white' : 'border border-pink-300 text-pink-500 hover:bg-pink-50'
          }`}
        >
          {p}
        </button>
      ))}
      <button onClick={() => onChange(page + 1)} disabled={page === total} className={nav}>→</button>
    </div>
  );
}

function LinkKeyCard({ linkKey, admins, onCopy, copied, onRegenerate, onUnlink, notice }) {
  return (
    <div className="card mb-8 p-6">
      <h2 className="mb-1 text-xl font-bold text-pink-500">Твой ключ дарителя</h2>
      <p className="mb-4 text-sm text-gray-600">
        Отправь этот ключ тому, кто хочет приготовить тебе подарки. Он вставит его у себя в панели
        и сможет добавлять подарки в твой магазин.
      </p>
      <div className="flex flex-wrap items-center gap-3">
        <code className="select-all rounded-xl bg-pink-50 px-4 py-2 text-xl font-bold tracking-widest text-pink-600">
          {linkKey}
        </code>
        <button onClick={onCopy} className="btn-primary">{copied ? 'Скопировано!' : 'Копировать'}</button>
        <button onClick={onRegenerate} className="btn-outline">Сменить ключ</button>
      </div>
      {notice && <p className="mt-3 text-sm text-red-500">{notice}</p>}

      <h3 className="mb-2 mt-6 font-bold text-pink-500">Подключённые дарители</h3>
      {admins.length === 0 ? (
        <p className="text-sm text-pink-400">Пока никто не подключён</p>
      ) : (
        <ul className="space-y-2">
          {admins.map((a) => (
            <li key={a.id} className="flex items-center justify-between rounded-xl bg-pink-50 px-4 py-2">
              <span className="font-semibold text-gray-700">{a.admin_username}</span>
              <button onClick={() => onUnlink(a.id)} className="text-sm font-semibold text-pink-500 hover:underline">
                Отвязать
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function ProfilePage() {
  const [profile, setProfile] = useState(null);
  const [admins, setAdmins] = useState([]);
  const [page, setPage] = useState(1);
  const [copied, setCopied] = useState(false);
  const [notice, setNotice] = useState('');
  const [confirmRegen, setConfirmRegen] = useState(false);
  const later = useTimeouts();
  const navigate = useNavigate();

  const load = useCallback(async () => {
    const [p, a] = await Promise.all([api.get('user/profile/'), api.get('gift-admin/my-admins/')]);
    setProfile(p.data);
    setAdmins(a.data);
  }, []);
  const { loading, error } = useLoad(load);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const copyKey = async () => {
    setNotice('');
    try {
      await navigator.clipboard.writeText(profile.link_key);
      setCopied(true);
      later(() => setCopied(false), 2000);
    } catch {
      setNotice('Не удалось скопировать — выдели ключ и скопируй вручную');
    }
  };

  const regenerate = async () => {
    setConfirmRegen(false);
    try {
      const { data } = await api.post('user/link-key/');
      setProfile((prev) => ({ ...prev, link_key: data.link_key }));
      setNotice('');
    } catch (err) {
      setNotice(errorMessage(err, 'Не удалось сменить ключ'));
    }
  };

  const unlink = async (linkId) => {
    try {
      await api.delete(`gift-admin/my-admins/${linkId}/`);
      setAdmins((prev) => prev.filter((a) => a.id !== linkId));
    } catch (err) {
      setNotice(errorMessage(err, 'Не удалось отвязать'));
    }
  };

  if (loading) return <FullScreenMessage>Загружаем...</FullScreenMessage>;
  if (error || !profile) return <FullScreenMessage>{error}</FullScreenMessage>;

  const history = profile.spin_history;
  const totalPages = Math.ceil(history.length / PAGE_SIZE);
  const rows = history.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return (
    <Page variant="games" width="max-w-4xl">
      <div className="mb-8 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Icon src={nearName} alt="Логотип" className="h-14 w-14" eager />
          <div>
            <h1 className="text-3xl font-extrabold text-pink-500">Привет, {profile.username}!</h1>
            <p className="text-pink-400">Начинаем наше лудоприключение в Hello Win</p>
          </div>
        </div>
        <button onClick={handleLogout} className="btn-outline">Выйти</button>
      </div>

      <div className="mb-8 grid grid-cols-2 gap-6">
        {[
          [coin, profile.balance, 'HelloCoin'],
          [spins, profile.total_spins, 'Спинов'],
        ].map(([icon, value, label]) => (
          <div key={label} className="card p-6 text-center">
            <Icon src={icon} alt={label} className="mx-auto mb-2 h-24 w-24" eager />
            <div className="text-3xl font-bold text-pink-500">{value}</div>
            <div className="text-pink-400">{label}</div>
          </div>
        ))}
      </div>

      <LinkKeyCard
        linkKey={profile.link_key}
        admins={admins}
        copied={copied}
        notice={notice}
        onCopy={copyKey}
        onRegenerate={() => setConfirmRegen(true)}
        onUnlink={unlink}
      />

      <Link
        to="/minigame"
        className="mb-8 flex items-center gap-4 rounded-2xl bg-gradient-to-r from-pink-500 to-purple-500 p-6 text-white shadow-lg transition hover:shadow-xl"
      >
        <Icon src={stage20} alt="Мини-игра" className="h-16 w-16 object-contain" />
        <div className="text-left">
          <h3 className="text-xl font-bold">Фистилка</h3>
          <p className="text-sm opacity-90">Отфисти хомяка!</p>
        </div>
      </Link>

      <div className="mb-8 grid grid-cols-1 gap-4 md:grid-cols-3">
        {NAV.map(({ to, icon, label }) => (
          <Link
            key={to}
            to={to}
            className="flex flex-col items-center gap-2 rounded-2xl bg-pink-500 py-4 text-center font-bold text-white shadow-md transition hover:scale-105 hover:bg-pink-600"
          >
            <Icon src={icon} alt={label} className="h-12 w-12" />
            {label}
          </Link>
        ))}
      </div>

      <div className="card p-6">
        <h2 className="mb-4 text-2xl font-bold text-pink-500">История спинов</h2>
        <ErrorBanner>{error}</ErrorBanner>
        {history.length === 0 ? (
          <p className="text-pink-400">Пока нет ни одного спина</p>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="border-b border-pink-100 text-pink-400">
                    <th className="py-2">Ставка</th>
                    <th className="py-2">Выигрыш</th>
                    <th className="py-2">Дата</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((spin) => (
                    <tr key={spin.id} className="border-b border-pink-50 text-gray-700">
                      <td className="py-2">{spin.bet}</td>
                      <td className="py-2">{spin.win_amount}</td>
                      <td className="py-2">{new Date(spin.created_at).toLocaleString('ru-RU')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {totalPages > 1 && <Pagination page={page} total={totalPages} onChange={setPage} />}
          </>
        )}
      </div>

      {confirmRegen && (
        <Modal onClose={() => setConfirmRegen(false)}>
          <h2 className="mb-3 text-2xl font-bold text-pink-500">Сменить ключ?</h2>
          <p className="mb-6 text-gray-700">
            Старый ключ перестанет работать для новых подключений. Уже подключённые дарители
            останутся.
          </p>
          <div className="flex justify-center gap-4">
            <button onClick={regenerate} className="btn-primary font-semibold">Сменить</button>
            <button onClick={() => setConfirmRegen(false)} className="rounded-xl bg-gray-200 px-6 py-2 font-semibold text-gray-700 transition hover:bg-gray-300">
              Отмена
            </button>
          </div>
        </Modal>
      )}
    </Page>
  );
}
