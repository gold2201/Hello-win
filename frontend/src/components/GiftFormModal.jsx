/** Форма создания/редактирования подарка (multipart, с превью картинки). */
import { useEffect, useRef, useState } from 'react';
import api, { errorMessage } from '../api';
import { gift as giftPlaceholder } from '../assets';
import Icon from './Icon';
import Modal from './Modal';
import { ErrorBanner } from './Page';

const FIELD = 'mb-1 block text-sm font-medium text-pink-600';

export default function GiftFormModal({ playerId, gift, onClose, onSaved }) {
  const [values, setValues] = useState(() => ({
    name: gift?.name ?? '',
    description: gift?.description ?? '',
    price: String(gift?.price ?? 0),
    required_spins: String(gift?.required_spins ?? 0),
    quantity: String(gift?.quantity ?? 1),
    is_active: gift?.is_active ?? true,
  }));
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(gift?.image_url ?? null);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const blobRef = useRef(null);

  useEffect(
    () => () => {
      if (blobRef.current) URL.revokeObjectURL(blobRef.current);
    },
    [],
  );

  const set = (key) => (e) => setValues((v) => ({ ...v, [key]: e.target.value }));

  const pickFile = (e) => {
    const picked = e.target.files?.[0];
    if (!picked) return;
    if (blobRef.current) URL.revokeObjectURL(blobRef.current);
    blobRef.current = URL.createObjectURL(picked);
    setFile(picked);
    setPreview(blobRef.current);
  };

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    const body = new FormData();
    body.append('name', values.name.trim());
    body.append('description', values.description);
    body.append('price', values.price || '0');
    body.append('required_spins', values.required_spins || '0');
    body.append('quantity', values.quantity || '0');
    body.append('is_active', values.is_active ? 'true' : 'false');
    if (file) body.append('image', file);
    try {
      const { data } = gift
        ? await api.patch(`gift-admin/gifts/${gift.id}/`, body)
        : await api.post(`gift-admin/players/${playerId}/gifts/`, body);
      onSaved(data, Boolean(gift));
    } catch (err) {
      setError(errorMessage(err, 'Не удалось сохранить подарок'));
      setSaving(false);
    }
  };

  return (
    <Modal onClose={onClose} className="max-w-lg text-left">
      <h2 className="mb-4 text-2xl font-bold text-pink-500">
        {gift ? 'Редактировать подарок' : 'Новый подарок'}
      </h2>
      <ErrorBanner>{error}</ErrorBanner>
      <form onSubmit={submit} className="space-y-3">
        <div>
          <label className={FIELD}>Название</label>
          <input className="input" value={values.name} onChange={set('name')} maxLength={200} required />
        </div>
        <div>
          <label className={FIELD}>Описание</label>
          <textarea className="input" rows={3} value={values.description} onChange={set('description')} />
        </div>
        <div className="grid grid-cols-3 gap-3">
          <div>
            <label className={FIELD}>Цена (монеты)</label>
            <input className="input" type="number" min="0" value={values.price} onChange={set('price')} />
          </div>
          <div>
            <label className={FIELD}>Спинов</label>
            <input className="input" type="number" min="0" value={values.required_spins} onChange={set('required_spins')} />
          </div>
          <div>
            <label className={FIELD}>Штук</label>
            <input className="input" type="number" min="0" value={values.quantity} onChange={set('quantity')} />
          </div>
        </div>
        <div>
          <label className={FIELD}>Картинка (до 5 МБ)</label>
          <div className="flex items-center gap-4">
            <Icon src={preview || giftPlaceholder} alt="Превью" className="h-20 w-20 rounded-xl bg-pink-50 object-contain p-1" eager />
            <input type="file" accept="image/*" onChange={pickFile} className="text-sm text-gray-600" />
          </div>
        </div>
        <label className="flex items-center gap-2 text-pink-600">
          <input
            type="checkbox"
            checked={values.is_active}
            onChange={(e) => setValues((v) => ({ ...v, is_active: e.target.checked }))}
          />
          Показывать игроку в магазине
        </label>
        <div className="flex justify-end gap-3 pt-2">
          <button type="button" onClick={onClose} className="rounded-xl bg-gray-200 px-6 py-2 font-semibold text-gray-700 transition hover:bg-gray-300">
            Отмена
          </button>
          <button type="submit" disabled={saving} className="btn-primary font-semibold">
            {saving ? 'Сохраняем...' : 'Сохранить'}
          </button>
        </div>
      </form>
    </Modal>
  );
}
