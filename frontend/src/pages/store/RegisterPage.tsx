import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Lock, Mail, Phone, User } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { authApi } from '../../lib/api/auth';
import { ApiClientError } from '../../lib/api/client';
import { isDemoMode } from '../../lib/api/config';

export const RegisterPage: React.FC = () => {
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
      nextErrors.name = 'Enter your full name (at least 2 characters).';
    }
    if (!/^[0-9]{10}$/.test(phone.trim())) {
      nextErrors.phone = 'Enter a valid 10-digit mobile number.';
    }
    if (email.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      nextErrors.email = 'Enter a valid email address.';
    }
    if (password.length < 8) {
      nextErrors.password = 'Password must be at least 8 characters.';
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
      setStatusMessage(
        'Demo mode uses the built-in sample customer profile. Account creation is disabled.'
      );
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
      if (err instanceof ApiClientError) {
        setApiError(err.message);
      } else {
        setApiError(err instanceof Error ? err.message : 'Unable to create account right now.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-12 pb-24 flex justify-center">
      <div className="w-full max-w-md bg-white rounded-card border border-line p-8 space-y-6 shadow-2xs">
        <div className="space-y-1.5">
          <h1 className="font-heading text-2xl sm:text-3xl font-medium text-ink">
            Create account
          </h1>
          <p className="text-xs text-muted">
            Save delivery addresses and track your Annapurna orders.
          </p>
        </div>

        {demoMode && (
          <div
            role="note"
            className="p-3.5 rounded-[10px] border border-amber-200 bg-amber-50 text-xs text-amber-800"
          >
            Demo mode active: registration is disabled in demo mode.
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate className="space-y-4">
          <Input
            label="Full Name"
            type="text"
            name="name"
            autoComplete="name"
            placeholder="Your full name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            error={errors.name}
            leftIcon={<User className="w-4 h-4" />}
            required
          />

          <Input
            label="Mobile Number"
            type="tel"
            name="phone"
            autoComplete="tel"
            placeholder="10-digit mobile number"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            error={errors.phone}
            leftIcon={<Phone className="w-4 h-4" />}
            required
          />

          <Input
            label="Email (Optional)"
            type="email"
            name="email"
            autoComplete="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={errors.email}
            leftIcon={<Mail className="w-4 h-4" />}
          />

          <Input
            label="Password"
            type="password"
            name="password"
            autoComplete="new-password"
            placeholder="Minimum 8 characters"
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
            {demoMode ? 'Validate Form (Demo)' : 'Create account'}
          </Button>
        </form>

        <div className="pt-2 border-t border-line flex items-center justify-between text-xs text-muted">
          <span>Already have an account?</span>
          <Link to="/login" className="font-semibold text-forest hover:underline">
            Sign in
          </Link>
        </div>
      </div>
    </div>
  );
};

export default RegisterPage;
