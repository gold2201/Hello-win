/** Задания: список с наградами и отправка заявки администратору. */
import { useCallback, useMemo, useState } from 'react';
import api, { errorMessage } from '../api';
import { coin, sounds } from '../assets';
import Confetti from '../components/Confetti';
import Icon from '../components/Icon';
import Modal from '../components/Modal';
import Page, { ErrorBanner, FullScreenMessage } from '../components/Page';
import StatsHeader from '../components/StatsHeader';
import { useSound } from '../hooks/useSound';
import { useTimeouts } from '../hooks/useTimeouts';
import useUserSummary, { useLoad } from '../hooks/useUserSummary';

export default function TaskClientPage() {
  const { balance, totalSpins, refresh } = useUserSummary();
  const [tasks, setTasks] = useState([]);
  const [requests, setRequests] = useState([]);
  const [error, setError] = useState('');
  const [sent, setSent] = useState(false);
  const [confetti, setConfetti] = useState(false);
  const [submitting, setSubmitting] = useState(null);
  const later = useTimeouts();
  const sendSound = useSound(sounds.sendRequest, { volume: 0.8 });

  const loadLists = useCallback(async () => {
    const [list, mine] = await Promise.all([api.get('tasks/'), api.get('tasks/my-requests/')]);
    setTasks(list.data);
    setRequests(mine.data);
  }, []);
  const load = useCallback(() => Promise.all([refresh(), loadLists()]), [refresh, loadLists]);
  const { loading, error: loadError } = useLoad(load);

  const { sorted, topIds, popularId } = useMemo(() => {
    const byReward = [...tasks].sort((a, b) => b.reward - a.reward);
    return {
      sorted: [...byReward].reverse(),
      topIds: new Set(byReward.slice(0, 2).map((t) => t.id)),
      popularId: byReward[2]?.id,
    };
  }, [tasks]);

  const pendingIds = useMemo(
    () => new Set(requests.filter((r) => r.status === 'pending').map((r) => r.task)),
    [requests],
  );

  const handleSubmit = async (taskId) => {
    if (submitting) return;
    setSubmitting(taskId);
    setError('');
    try {
      await api.post('tasks/request/', { task_id: taskId });
      sendSound.play();
      setSent(true);
      setConfetti(true);
      later(() => setConfetti(false), 2000);
      await loadLists();
    } catch (err) {
      setError(errorMessage(err, 'Ошибка при отправке запроса'));
    } finally {
      setSubmitting(null);
    }
  };

  if (loading) return <FullScreenMessage>Загружаем...</FullScreenMessage>;

  return (
    <Page>
      {confetti && <Confetti count={20} />}
      <StatsHeader balance={balance} totalSpins={totalSpins} />
      <h1 className="mb-6 text-center text-3xl font-extrabold text-pink-500">Задания</h1>
      <ErrorBanner>{error || loadError}</ErrorBanner>

      {sorted.length === 0 ? (
        <p className="text-center text-xl text-pink-400">Ваш админ пока не добавил задания</p>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {sorted.map((task) => (
            <div key={task.id} className="card relative flex animate-fade-in-up flex-col p-6">
              {topIds.has(task.id) && (
                <div className="absolute right-3 top-3 rounded-full bg-gradient-to-r from-pink-500 to-purple-500 px-3 py-1 text-xs font-bold text-white shadow-lg">
                  В топе
                </div>
              )}
              {popularId === task.id && (
                <div className="absolute right-3 top-3 rounded-full bg-gradient-to-r from-yellow-400 to-orange-400 px-3 py-1 text-xs font-bold text-white shadow-lg">
                  Популярно
                </div>
              )}
              <h2 className="text-xl font-bold text-pink-500">{task.title}</h2>
              <p className="mt-2 flex-1 text-sm text-gray-600">{task.description}</p>
              <div className="mt-4 flex items-center justify-between">
                <span className="flex items-center gap-1 font-semibold text-pink-500">
                  Додеп: {task.reward}
                  <Icon src={coin} alt="Монеты" className="h-8 w-8" />
                </span>
                {pendingIds.has(task.id) ? (
                  <span className="cursor-not-allowed rounded-xl bg-gray-300 px-5 py-2 font-semibold text-gray-600">
                    Ожидает подтверждения
                  </span>
                ) : (
                  <button onClick={() => handleSubmit(task.id)} disabled={submitting !== null} className="btn-primary px-5 font-semibold">
                    Выполнить
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {sent && (
        <Modal onClose={() => setSent(false)}>
          <h2 className="mb-4 text-2xl font-bold text-pink-500">Запрос отправлен</h2>
          <p className="mb-6 text-gray-700">Ваш админ проверяет сладость...</p>
          <button onClick={() => setSent(false)} className="btn-primary font-semibold">Закрыть</button>
        </Modal>
      )}
    </Page>
  );
}
