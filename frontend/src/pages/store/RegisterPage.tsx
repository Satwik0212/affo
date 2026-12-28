import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { translateApiError } from '../../i18n/formatters';
import { ArrowRight, Lock, Mail, Phone, User } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { authApi } from '../../lib/api/auth';
import { isDemoMode } from '../../lib/api/config';

export const RegisterPage: React.FC = () => {
  const { t } = useTranslation();
  const demoMode = isDemoMode();
  const navigate = useNavigate();
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState<{
    name?: string;
    phone?: string;
    email?: string;
    password?: string;
  }>({});
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);

  const validate = (): boolean => {
    const nextErrors: {
      name?: string;
      phone?: string;
      email?: string;
      password?: string;
    } = {};
    if (name.trim().length < 2) {
      nextErrors.name = t('auth.fullNameError');
    }
    if (!/^[0-9]{10}$/.test(phone.trim())) {
      nextErrors.phone = t('auth.mobileError');
    }
    if (email.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      nextErrors.email = t('auth.emailError');
    }
    if (password.length < 8) {
      nextErrors.password = t('auth.passwordMinError');
    }
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatusMessage(null);
    setApiError(null);
    if (!validate()) return;

    if (demoMode) {
      setStatusMessage(t('auth.registerDemoSubmitMsg'));
      return;
    }

    setSubmitting(true);
    try {
      await authApi.register({
        name: name.trim(),
        phone: phone.trim(),
        email: email.trim() || undefined,
        password,
      });
      navigate('/account', { replace: true });
    } catch (err) {
      setApiError(translateApiError(err, t('auth.unableToRegister'), t));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-12 pb-24 flex justify-center">
      <div className="w-full max-w-md bg-white rounded-card border border-line p-8 space-y-6 shadow-2xs">
        <div className="space-y-1.5">
          <h1 className="font-heading text-2xl sm:text-3xl font-medium text-ink">
            {t('auth.registerTitle')}
          </h1>
          <p className="text-xs text-muted">
            {t('auth.registerSubtitle')}
          </p>
        </div>

        {demoMode && (
          <div
            role="note"
            className="p-3.5 rounded-[10px] border border-amber-200 bg-amber-50 text-xs text-amber-800"
          >
            {t('auth.registerDemoNote')}
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate className="space-y-4">
          <Input
            label={t('auth.fullNameLabel')}
            type="text"
            name="name"
            autoComplete="name"
            placeholder={t('auth.fullNamePlaceholder')}
            value={name}
            onChange={(e) => setName(e.target.value)}
            error={errors.name}
            leftIcon={<User className="w-4 h-4" />}
            required
          />

          <Input
            label={t('auth.mobileLabel')}
            type="tel"
            name="phone"
            autoComplete="tel"
            placeholder={t('auth.mobilePlaceholder')}
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            error={errors.phone}
            leftIcon={<Phone className="w-4 h-4" />}
            required
          />

          <Input
            label={t('auth.emailOptionalLabel')}
            type="email"
            name="email"
            autoComplete="email"
            placeholder={t('auth.emailPlaceholder')}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={errors.email}
            leftIcon={<Mail className="w-4 h-4" />}
          />

          <Input
            label={t('auth.passwordLabel')}
            type="password"
            name="password"
            autoComplete="new-password"
            placeholder={t('auth.passwordMinPlaceholder')}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={errors.password}
            leftIcon={<Lock className="w-4 h-4" />}
            required
          />

          {apiError && (
            <p role="alert" className="text-xs text-red bg-red/10 border border-red/20 rounded-lg px-3 py-2">
              {apiError}
            </p>
          )}

          {statusMessage && (
            <p role="status" className="text-xs text-muted bg-cream border border-line rounded-lg px-3 py-2">
              {statusMessage}
            </p>
          )}

          <Button
            type="submit"
            variant="primary"
            size="lg"
            fullWidth
            isLoading={submitting}
            icon={<ArrowRight className="w-4 h-4" />}
          >
            {demoMode ? t('auth.validateDemo') : t('auth.createAccountCta')}
          </Button>
        </form>

        <div className="pt-2 border-t border-line flex items-center justify-between text-xs text-muted">
          <span>{t('auth.alreadyHaveAccount')}</span>
          <Link to="/login" className="font-semibold text-forest hover:underline">
            {t('auth.signInCta')}
          </Link>
        </div>
      </div>
    </div>
  );
};

export default RegisterPage;
