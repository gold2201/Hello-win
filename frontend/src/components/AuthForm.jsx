/** Общая обёртка форм входа/регистрации (логотип, заголовок, ошибка, кнопка, ссылка). */
import { Link } from 'react-router-dom';
import { nearName } from '../assets';
import Icon from './Icon';
import Page, { ErrorBanner } from './Page';

export default function AuthForm({ title, error, loading, submitLabel, loadingLabel, onSubmit, footer, children }) {
  return (
    <Page variant="main" center>
      <form
        onSubmit={onSubmit}
        className={`card mx-auto w-full max-w-md p-8 ${error ? 'animate-shake' : 'animate-fade-in-up'}`}
      >
        <div className="mb-8 text-center">
          <div className="mb-2 flex items-center justify-center gap-2">
            <Icon src={nearName} alt="Логотип" className="h-10 w-10" eager />
            <h1 className="text-3xl font-extrabold text-pink-500">Hello Win</h1>
          </div>
          <p className="mt-1 text-pink-400">{title}</p>
        </div>
        <ErrorBanner>{error}</ErrorBanner>
        {children}
        <button type="submit" disabled={loading} className="btn-primary w-full py-3">
          {loading ? loadingLabel : submitLabel}
        </button>
        <p className="mt-4 text-center text-pink-400">
          {footer.text}{' '}
          <Link to={footer.to} className="font-semibold text-pink-500 hover:underline">
            {footer.link}
          </Link>
        </p>
      </form>
    </Page>
  );
}
