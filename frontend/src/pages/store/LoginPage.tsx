import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Lock, Mail } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { isDemoMode } from '../../lib/api/config';

export const LoginPage: React.FC = () => {
  const demoMode = isDemoMode();
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState<{ identifier?: string; password?: string }>({});
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const validate = (): boolean => {
    const nextErrors: { identifier?: string; password?: string } = {};
    if (!identifier.trim()) {
      nextErrors.identifier = 'Enter your email address or mobile number.';
    }
    if (!password) {
      nextErrors.password = 'Enter your password.';
    }
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!validate()) return;
    setStatusMessage(
      demoMode
        ? 'Demo mode uses the built-in sample customer profile. Live sign-in is disabled.'
        : 'Live authentication is unavailable until backend session integration is enabled.'
    );
  };

  return (
    <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-12 pb-24 flex justify-center">
      <div className="w-full max-w-md bg-white rounded-card border border-line p-8 space-y-6 shadow-2xs">
        <div className="space-y-1.5">
          <h1 className="font-heading text-2xl sm:text-3xl font-medium text-ink">
            Sign in
          </h1>
          <p className="text-xs text-muted">
            Access your orders, saved addresses, and account settings.
          </p>
        </div>

        <div
          role="note"
          className="p-3.5 rounded-[10px] border border-amber-200 bg-amber-50 text-xs text-amber-800"
        >
          {demoMode
            ? 'Demo mode active: browse the sample customer profile on the Account page without signing in.'
            : 'Live customer login is currently unavailable pending backend session integration.'}
        </div>

        <form onSubmit={handleSubmit} noValidate className="space-y-4">
          <Input
            label="Email or Mobile"
            type="text"
            name="identifier"
            autoComplete="username"
            placeholder="you@example.com or 9876543210"
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
            error={errors.identifier}
            leftIcon={<Mail className="w-4 h-4" />}
            required
          />

          <Input
            label="Password"
            type="password"
            name="password"
            autoComplete="current-password"
            placeholder="Enter your password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={errors.password}
            leftIcon={<Lock className="w-4 h-4" />}
            required
          />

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
            disabled={!demoMode}
            icon={<ArrowRight className="w-4 h-4" />}
          >
            {demoMode ? 'Continue in Demo Mode' : 'Sign in unavailable'}
          </Button>
        </form>

        <div className="pt-2 border-t border-line flex items-center justify-between text-xs text-muted">
          <span>New to Annapurna?</span>
          <Link to="/register" className="font-semibold text-forest hover:underline">
            Create an account
          </Link>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
