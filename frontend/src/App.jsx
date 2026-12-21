/** Маршрутизация: страницы грузятся лениво, приватные маршруты разделены по ролям. */
import { lazy, Suspense, useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useNavigate } from 'react-router-dom';
import { FullScreenMessage } from './components/Page';
import { getRole, homeFor, isAuthenticated } from './utils/auth';

const HomePage = lazy(() => import('./pages/HomePage'));
const LoginPage = lazy(() => import('./pages/LoginPage'));
const RegisterPage = lazy(() => import('./pages/RegisterPage'));
const ProfilePage = lazy(() => import('./pages/ProfilePage'));
const SlotPage = lazy(() => import('./pages/SlotPage'));
const GiftsPage = lazy(() => import('./pages/GiftsPage'));
const TaskClientPage = lazy(() => import('./pages/TaskClientPage'));
const MiniGamePage = lazy(() => import('./pages/MiniGamePage'));
const AdminPanelPage = lazy(() => import('./pages/AdminPanelPage'));
const AdminPlayerGiftsPage = lazy(() => import('./pages/AdminPlayerGiftsPage'));

/** Пускает только пользователя нужной роли, остальных отправляет на их главную. */
function Private({ role, children }) {
  if (!isAuthenticated()) return <Navigate to="/login" replace />;
  const current = getRole();
  return current === role ? children : <Navigate to={homeFor(current)} replace />;
}

/** Перенаправляет на /login, когда api.js сообщает о потере сессии. */
function LogoutListener() {
  const navigate = useNavigate();
  useEffect(() => {
    const onLogout = () => navigate('/login', { replace: true });
    window.addEventListener('auth:logout', onLogout);
    return () => window.removeEventListener('auth:logout', onLogout);
  }, [navigate]);
  return null;
}

const ROUTES = [
  ['player', '/profile', ProfilePage],
  ['player', '/slot', SlotPage],
  ['player', '/gifts', GiftsPage],
  ['player', '/tasks', TaskClientPage],
  ['player', '/minigame', MiniGamePage],
  ['gift_admin', '/admin-panel', AdminPanelPage],
  ['gift_admin', '/admin-panel/players/:playerId', AdminPlayerGiftsPage],
];

export default function App() {
  return (
    <BrowserRouter>
      <LogoutListener />
      <Suspense fallback={<FullScreenMessage>Загружаем...</FullScreenMessage>}>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          {ROUTES.map(([role, path, Page]) => (
            <Route
              key={path}
              path={path}
              element={
                <Private role={role}>
                  <Page />
                </Private>
              }
            />
          ))}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
