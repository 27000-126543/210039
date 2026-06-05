import type { TaskStatus } from '@/types';
import { clsx } from 'clsx';

interface StatusBadgeProps {
  status: TaskStatus;
  size?: 'sm' | 'md';
}

const statusConfig: Record<TaskStatus, { label: string; bgColor: string; textColor: string }> = {
  pending: { label: '待提交', bgColor: 'bg-gray-100', textColor: 'text-gray-700' },
  active_site_detection: { label: '活性区划分', bgColor: 'bg-indigo-100', textColor: 'text-indigo-700' },
  param_validation: { label: '参数校验', bgColor: 'bg-amber-100', textColor: 'text-amber-700' },
  calculating: { label: 'QM/MM计算中', bgColor: 'bg-emerald-100', textColor: 'text-emerald-700' },
  reaction_scan: { label: '反应坐标扫描', bgColor: 'bg-violet-100', textColor: 'text-violet-700' },
  completed: { label: '完成', bgColor: 'bg-emerald-100', textColor: 'text-emerald-700' },
  error: { label: '异常', bgColor: 'bg-red-100', textColor: 'text-red-700' },
};

export const StatusBadge = ({ status, size = 'md' }: StatusBadgeProps) => {
  const config = statusConfig[status];
  const sizeClasses = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-3 py-1 text-sm';

  return (
    <span
      className={clsx(
        'inline-flex items-center rounded-full font-medium',
        config.bgColor,
        config.textColor,
        sizeClasses
      )}
    >
      {status === 'calculating' || status === 'reaction_scan' || status === 'active_site_detection' || status === 'param_validation' ? (
        <>
          <span className="w-2 h-2 rounded-full bg-current mr-2 animate-pulse" />
          {config.label}
        </>
      ) : (
        config.label
      )}
    </span>
  );
};

export default StatusBadge;
