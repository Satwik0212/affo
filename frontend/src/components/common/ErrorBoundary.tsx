import React from 'react';
import { withTranslation, type WithTranslation } from 'react-i18next';
import '../../i18n';
import { Button } from '../ui/Button';
import { AlertTriangle, RotateCw } from 'lucide-react';

interface ErrorBoundaryState {
  hasError: boolean;
}

/** Catches unexpected runtime or lazy-chunk render errors and displays a safe recovery UI. */
class ErrorBoundaryBase extends React.Component<
  { children: React.ReactNode } & WithTranslation,
  ErrorBoundaryState
> {
  constructor(props: { children: React.ReactNode } & WithTranslation) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  render() {
    const { t } = this.props;
    if (this.state.hasError) {
      return (
        <div
          role="alert"
          className="min-h-[60vh] flex flex-col items-center justify-center p-6 text-center space-y-4 bg-cream"
        >
          <div className="w-14 h-14 rounded-full bg-red/10 text-red flex items-center justify-center">
            <AlertTriangle className="w-7 h-7" />
          </div>
          <h1 className="font-heading text-2xl font-medium text-ink">
            {t('shared.errorBoundary.title')}
          </h1>
          <p className="text-xs text-muted max-w-md leading-relaxed">
            {t('shared.errorBoundary.message')}
          </p>
          <div className="flex items-center gap-3 pt-2">
            <Button
              type="button"
              variant="primary"
              size="sm"
              onClick={() => window.location.reload()}
              icon={<RotateCw className="w-4 h-4" />}
            >
              {t('shared.errorBoundary.reload')}
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => {
                window.location.href = '/';
              }}
            >
              {t('shared.errorBoundary.returnHome')}
            </Button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

export const ErrorBoundary = withTranslation()(ErrorBoundaryBase);
