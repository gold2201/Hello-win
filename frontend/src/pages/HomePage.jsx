/** Лендинг: описание игры и ссылки на вход/регистрацию. */
import { Link } from 'react-router-dom';
import { coin, gift, nearName, spins, tasks } from '../assets';
import FloatingBackground from '../components/FloatingBackground';
import Icon from '../components/Icon';

const STEPS = [
  { icon: spins, title: 'Депай', text: 'Депай в слот-машину и получай HelloCoin за выигрышных хомяков.' },
  { icon: tasks, title: 'Делай додеп', text: 'Выполняй задания и получай автоматический додеп на баланс.' },
  { icon: gift, title: 'Устал депать?', text: 'Трать HelloCoin или спины на призы, которые для тебя приготовили.' },
];

export default function HomePage() {
  return (
    <div className="relative flex min-h-screen flex-col overflow-hidden bg-gradient-to-br from-pink-100 via-white to-purple-100">
      <FloatingBackground variant="main" />

      <header className="relative z-10 flex items-center justify-between px-6 py-4 md:px-10">
        <div className="flex items-center gap-2">
          <Icon src={nearName} alt="Логотип" className="h-16 w-16" eager />
          <span className="text-3xl font-extrabold text-pink-500">Hello Win</span>
        </div>
        <nav className="flex gap-3">
          <Link to="/login" className="btn-outline text-lg">Войти</Link>
          <Link to="/register" className="btn-primary rounded-full px-7 text-lg">Регистрация</Link>
        </nav>
      </header>

      <section className="relative z-10 flex flex-1 flex-col items-center justify-center px-6 py-6 text-center md:px-10">
        <Icon src={spins} alt="Слот-машина" className="mb-3 h-24 w-24 animate-bounce-slow" eager />
        <h1 className="mb-2 text-4xl font-extrabold text-pink-500 md:text-5xl">
          Депни в казино…<br />и выиграй еще больше додепа
          <Icon src={coin} alt="Монеты" className="inline-block h-24 w-24" eager />
        </h1>
        <p className="mb-6 max-w-2xl text-lg text-pink-400 md:text-xl">
          Депай в задания, депай в слот, додепай в подарки и получай мегадодепы
        </p>
        <div className="flex flex-col gap-3 sm:flex-row">
          <Link to="/profile" className="btn-primary animate-pulse-soft rounded-full px-8 py-3 text-lg">
            Начать депать
          </Link>
          <Link
            to="/login"
            className="rounded-full border-2 border-pink-300 bg-white px-8 py-3 text-lg font-bold text-pink-500 shadow-md transition hover:bg-pink-50"
          >
            У меня уже есть куда депнуть
          </Link>
        </div>
      </section>

      <section className="relative z-10 px-6 pb-6 md:px-10">
        <h2 className="mb-4 text-center text-3xl font-bold text-pink-500">Как это работает</h2>
        <div className="mx-auto grid max-w-6xl grid-cols-1 gap-6 md:grid-cols-3">
          {STEPS.map(({ icon, title, text }) => (
            <div key={title} className="card p-6 text-center transition hover:-translate-y-1 hover:shadow-xl">
              <Icon src={icon} alt={title} className="mx-auto mb-2 h-20 w-20" />
              <h3 className="mb-1 text-xl font-bold text-pink-500">{title}</h3>
              <p className="text-base text-gray-600">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <footer className="relative z-10 py-3 text-center text-base text-pink-400">
        <p>Сделано с любовью, кодом и множеством додепов</p>
      </footer>
    </div>
  );
}
