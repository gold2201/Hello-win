/** Каркас страницы: градиентный фон, декоративный слой и контейнер контента. */
import FloatingBackground from './FloatingBackground';

export default function Page({ children, variant = 'games', width = 'max-w-7xl', center = false }) {
  return (
    <div
      className={`relative min-h-screen overflow-hidden bg-gradient-to-br from-pink-100 via-white to-purple-100 ${
        center ? 'flex items-center justify-center p-4' : ''
      }`}
    >
      <FloatingBackground variant={variant} />
      <div className={`relative z-10 mx-auto w-full px-4 py-6 ${center ? '' : width}`}>
        {children}
      </div>
    </div>
  );
}

export function FullScreenMessage({ children }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-pink-50 text-xl text-pink-500">
      {children}
    </div>
  );
}

export function ErrorBanner({ children }) {
  if (!children) return null;
  return (
    <div className="mb-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-600">
      {children}
    </div>
  );
}
