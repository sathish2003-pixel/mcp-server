import React from 'react';
import { CheckCircle, XCircle, Loader2, Clock } from 'lucide-react';

interface StatusIndicatorProps {
  status: 'pending' | 'running' | 'completed' | 'failed';
  text?: string;
  executionTime?: number;
}

export const StatusIndicator: React.FC<StatusIndicatorProps> = ({
  status,
  text,
  executionTime,
}) => {
  const statusConfig = {
    pending: {
      icon: <Clock className="w-4 h-4" />,
      color: 'text-gray-500',
      bgColor: 'bg-gray-100 dark:bg-gray-700',
    },
    running: {
      icon: <Loader2 className="w-4 h-4 animate-spin" />,
      color: 'text-blue-500',
      bgColor: 'bg-blue-100 dark:bg-blue-900/30',
    },
    completed: {
      icon: <CheckCircle className="w-4 h-4" />,
      color: 'text-green-500',
      bgColor: 'bg-green-100 dark:bg-green-900/30',
    },
    failed: {
      icon: <XCircle className="w-4 h-4" />,
      color: 'text-red-500',
      bgColor: 'bg-red-100 dark:bg-red-900/30',
    },
  };

  const config = statusConfig[status];

  return (
    <div
      className={`inline-flex items-center space-x-2 px-3 py-1 rounded-full text-sm ${config.bgColor}`}
    >
      <span className={config.color}>{config.icon}</span>
      {text && <span className={config.color}>{text}</span>}
      {executionTime !== undefined && status === 'completed' && (
        <span className="text-gray-400 text-xs">({executionTime.toFixed(0)}ms)</span>
      )}
    </div>
  );
};
