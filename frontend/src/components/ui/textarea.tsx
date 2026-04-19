'use client';

import * as React from 'react';
import { cn } from '@/lib/utils';

export interface TextareaProps
  extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  error?: string;
  label?: string;
  helperText?: string;
  maxLength?: number;
}

const Textarea = React.forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ className, error, label, helperText, maxLength, ...props }, ref) => {
    const charCount = props.value?.toString().length || 0;

    return (
      <div className="w-full">
        {label && (
          <label className="block text-sm font-medium text-gray-700 mb-1.5">
            {label}
            {props.required && <span className="text-red-500 ml-1">*</span>}
          </label>
        )}
        <textarea
          className={cn(
            'flex min-h-[100px] w-full rounded-xl border bg-white px-4 py-3 text-sm text-gray-900',
            'placeholder:text-gray-400',
            'focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400',
            'disabled:cursor-not-allowed disabled:opacity-50 disabled:bg-gray-50',
            'resize-y transition-all duration-200',
            error
              ? 'border-red-300 focus:border-red-400 focus:ring-red-300/30'
              : 'border-gray-300 hover:border-gray-400',
            className
          )}
          ref={ref}
          maxLength={maxLength}
          {...props}
        />
        <div className="flex items-center justify-between mt-1.5">
          {error ? (
            <p className="text-xs text-red-500">{error}</p>
          ) : helperText ? (
            <p className="text-xs text-gray-400">{helperText}</p>
          ) : (
            <span />
          )}
          {maxLength && (
            <p className={cn('text-xs', charCount > maxLength * 0.9 ? 'text-amber-500' : 'text-gray-400')}>
              {charCount}/{maxLength}
            </p>
          )}
        </div>
      </div>
    );
  }
);
Textarea.displayName = 'Textarea';

export { Textarea };
