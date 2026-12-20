import React, { forwardRef, useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';
import { cn } from '../../lib/utils';

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ className, label, error, helperText, leftIcon, rightIcon, id, type, ...props }, ref) => {
    const [showPassword, setShowPassword] = useState(false);
    const isPassword = type === 'password';
    const hasPasswordToggle = isPassword && !rightIcon;
    const resolvedType = isPassword && showPassword ? 'text' : type;
    const inputId = id || (label ? label.toLowerCase().replace(/\s+/g, '-') : undefined);

    return (
      <div className="w-full">
        {label && (
          <label
            htmlFor={inputId}
            className="block text-xs font-semibold uppercase tracking-wider text-muted mb-1.5"
          >
            {label}
            {props.required && <span className="text-red ml-1">*</span>}
          </label>
        )}
        <div className="relative flex items-center">
          {leftIcon && (
            <div className="absolute left-3.5 text-muted pointer-events-none flex items-center">
              {leftIcon}
            </div>
          )}
          <input
            id={inputId}
            ref={ref}
            type={resolvedType}
            className={cn(
              'w-full bg-surface text-ink rounded-[10px] border border-border px-4 py-2.5 text-sm transition-colors duration-150',
              'placeholder:text-muted/60 focus:outline-none focus:border-forest focus:ring-1 focus:ring-forest',
              'h-12 min-h-[48px]',
              leftIcon && 'pl-10',
              (rightIcon || hasPasswordToggle) && 'pr-10',
              error && 'border-red focus:border-red focus:ring-red',
              className
            )}
            {...props}
          />
          {hasPasswordToggle ? (
            <button
              type="button"
              onClick={() => setShowPassword((prev) => !prev)}
              aria-label={showPassword ? 'Hide password' : 'Show password'}
              aria-pressed={showPassword}
              title={showPassword ? 'Hide password' : 'Show password'}
              className="absolute right-3.5 text-muted hover:text-ink transition-colors flex items-center p-1 rounded cursor-pointer"
            >
              {showPassword ? (
                <EyeOff className="w-4 h-4" />
              ) : (
                <Eye className="w-4 h-4" />
              )}
            </button>
          ) : rightIcon ? (
            <div className="absolute right-3.5 text-muted flex items-center">
              {rightIcon}
            </div>
          ) : null}
        </div>
        {error ? (
          <p className="mt-1 text-xs text-red font-medium flex items-center gap-1">
            {error}
          </p>
        ) : helperText ? (
          <p className="mt-1 text-xs text-muted">{helperText}</p>
        ) : null}
      </div>
    );
  }
);

Input.displayName = 'Input';
