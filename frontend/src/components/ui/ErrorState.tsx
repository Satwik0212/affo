import React from 'react';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { AlertCircle, RefreshCw } from 'lucide-react';
import { Button } from './Button';
import { cn } from '../../lib/utils';

export interface ErrorStateProps {
  title?: string;
  message?: string;
  onRetry?: () => void;
  className?: string;
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title,
  message,
  onRetry,
  className,
}) => {
  const { t } = useTranslation();
  const displayTitle = title ?? t('shared.errorState.defaultTitle');
  const displayMessage = message ?? t('shared.errorState.defaultMessage');

  return (
    <div
      role="alert"
      className={cn(
        'flex flex-col items-center justify-center p-8 text-center rounded-card bg-red-50/50 border border-brand-red/20 my-4',
        className
      )}
    >
      <div className="w-14 h-14 rounded-full bg-brand-red-light flex items-center justify-center text-brand-red mb-3">
        <AlertCircle className="w-7 h-7" />
      </div>
      <h3 className="font-heading text-lg font-bold text-app-text">{displayTitle}</h3>
      <p className="text-sm text-muted max-w-sm mt-1">{displayMessage}</p>
      {onRetry && (
        <Button
          onClick={onRetry}
          variant="outline"
          size="sm"
          className="mt-4"
          icon={<RefreshCw className="w-3.5 h-3.5" />}
        >
          {t('shared.errorState.tryAgain')}
        </Button>
      )}
    </div>
  );
};
