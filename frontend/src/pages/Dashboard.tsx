import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FlaskConical,
  Play,
  CheckCircle,
  XCircle,
  Clock,
  TrendingUp,
  Zap,
  ChevronRight,
  Activity,
  BarChart3,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
  BarChart,
  Bar,
} from 'recharts';
import { statsAPI, taskAPI } from '@/services/api';
import type { DashboardStats, Task } from '@/types';
import { StatusBadge } from '@/components/StatusBadge';

interface DailyStat {
  date: string;
  tasks_created: number;
  tasks_completed: number;
  average_barrier: number;
}

const Dashboard = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [recentTasks, setRecentTasks] = useState<Task[]>([]);
  const [dailyStats, setDailyStats] = useState<DailyStat[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [statsRes, tasksRes, dailyRes] = await Promise.all([
        statsAPI.getDashboardStats(),
        taskAPI.getTasks(1, 5),
        statsAPI.getDailyStats(30),
      ]);
      setStats(statsRes.data);
      setRecentTasks(tasksRes.data.items);
      setDailyStats(dailyRes.data);
    } catch (err) {
      console.error('加载数据失败', err);
    } finally {
      setLoading(false);
    }
  };

  const StatCard = ({
    title,
    value,
    icon: Icon,
    color,
    subtitle,
  }: {
    title: string;
    value: string | number;
    icon: any;
    color: string;
    subtitle?: string;
  }) => (
    <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-gray-500 text-sm font-medium">{title}</p>
          <p className="text-3xl font-bold text-gray-800 mt-2">{value}</p>
          {subtitle && <p className="text-sm text-gray-400 mt-1">{subtitle}</p>}
        </div>
        <div className={`p-3 rounded-lg ${color}`}>
          <Icon className="w-6 h-6 text-white" />
        </div>
      </div>
    </div>
  );

  const ProgressRing = ({ percentage, size = 120, strokeWidth = 10 }: { percentage: number; size?: number; strokeWidth?: number }) => {
    const radius = (size - strokeWidth) / 2;
    const circumference = radius * 2 * Math.PI;
    const offset = circumference - (percentage / 100) * circumference;

    return (
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke="#e5e7eb"
          strokeWidth={strokeWidth}
          fill="none"
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke="url(#progressGradient)"
          strokeWidth={strokeWidth}
          fill="none"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className="transition-all duration-1000 ease-out"
        />
        <defs>
          <linearGradient id="progressGradient" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#7c3aed" />
            <stop offset="100%" stopColor="#a78bfa" />
          </linearGradient>
        </defs>
      </svg>
    );
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-10 h-10 border-4 border-primary-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  const completionRate = stats?.completion_rate ?? 0;
  const avgBarrier = stats?.avg_reaction_barrier ?? 0;
  const avgTime = stats?.avg_computation_time ?? 0;

  const chartData = dailyStats.map((d) => ({
    ...d,
    date: d.date.slice(5),
  }));

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          title="总任务数"
          value={stats?.total_tasks ?? 0}
          icon={FlaskConical}
          color="bg-primary-500"
        />
        <StatCard
          title="运行中"
          value={stats?.running_tasks ?? 0}
          icon={Play}
          color="bg-emerald-500"
          subtitle="正在进行计算"
        />
        <StatCard
          title="已完成"
          value={stats?.completed_tasks ?? 0}
          icon={CheckCircle}
          color="bg-emerald-600"
        />
        <StatCard
          title="异常任务"
          value={stats?.error_tasks ?? 0}
          icon={XCircle}
          color="bg-red-500"
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-500 text-sm font-medium">模拟完成率</p>
              <p className="text-4xl font-bold text-gray-800 mt-3">{completionRate.toFixed(1)}%</p>
              <p className="text-sm text-gray-400 mt-1">完成率</p>
            </div>
            <div className="relative flex items-center justify-center">
              <ProgressRing percentage={completionRate} size={110} strokeWidth={9} />
              <div className="absolute inset-0 flex items-center justify-center">
                <Zap className="w-6 h-6 text-violet-500" />
              </div>
            </div>
          </div>
          <div className="mt-4 h-2 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="h-full rounded-full bg-gradient-to-r from-violet-500 to-purple-400 transition-all duration-1000"
              style={{ width: `${completionRate}%` }}
            />
          </div>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-gray-500 text-sm font-medium">平均势垒</p>
              <p className="text-4xl font-bold text-gray-800 mt-3">
                {avgBarrier.toFixed(1)}
              </p>
              <p className="text-sm text-gray-400 mt-1">kcal/mol</p>
            </div>
            <div className="p-3 rounded-lg bg-indigo-500">
              <TrendingUp className="w-6 h-6 text-white" />
            </div>
          </div>
          <div className="mt-4 flex items-center space-x-2">
            <div className="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-blue-400 transition-all duration-1000"
                style={{ width: `${Math.min((avgBarrier / 50) * 100, 100)}%` }}
              />
            </div>
            <span className="text-xs text-gray-400">50</span>
          </div>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-gray-500 text-sm font-medium">计算耗时</p>
              <p className="text-4xl font-bold text-gray-800 mt-3">
                {avgTime.toFixed(1)}
              </p>
              <p className="text-sm text-gray-400 mt-1">小时 (avg)</p>
            </div>
            <div className="p-3 rounded-lg bg-amber-500">
              <Clock className="w-6 h-6 text-white" />
            </div>
          </div>
          <div className="mt-4 flex items-center space-x-2">
            <div className="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-amber-500 to-yellow-400 transition-all duration-1000"
                style={{ width: `${Math.min((avgTime / 48) * 100, 100)}%` }}
              />
            </div>
            <span className="text-xs text-gray-400">48h</span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center space-x-2 mb-6">
            <BarChart3 className="w-5 h-5 text-primary-500" />
            <h3 className="text-lg font-semibold text-gray-800">每日任务趋势</h3>
          </div>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="date" tick={{ fontSize: 12 }} stroke="#9ca3af" />
              <YAxis tick={{ fontSize: 12 }} stroke="#9ca3af" />
              <Tooltip
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #e5e7eb',
                  boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
                }}
              />
              <Legend />
              <Bar dataKey="tasks_created" name="创建任务" fill="#6366f1" radius={[4, 4, 0, 0]} />
              <Bar dataKey="tasks_completed" name="完成任务" fill="#10b981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center space-x-2 mb-6">
            <Activity className="w-5 h-5 text-indigo-500" />
            <h3 className="text-lg font-semibold text-gray-800">平均势垒趋势</h3>
          </div>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="date" tick={{ fontSize: 12 }} stroke="#9ca3af" />
              <YAxis tick={{ fontSize: 12 }} stroke="#9ca3af" unit=" kcal" />
              <Tooltip
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #e5e7eb',
                  boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
                }}
                formatter={(value: number) => [`${value.toFixed(1)} kcal/mol`, '平均势垒']}
              />
              <Legend />
              <Line
                type="monotone"
                dataKey="average_barrier"
                name="平均势垒"
                stroke="#6366f1"
                strokeWidth={2}
                dot={{ fill: '#6366f1', r: 3 }}
                activeDot={{ r: 5, fill: '#4f46e5' }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-100">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-100">
          <h2 className="text-lg font-semibold text-gray-800">最近任务</h2>
          <Link
            to="/tasks"
            className="text-primary-600 hover:text-primary-700 text-sm font-medium flex items-center"
          >
            查看全部 <ChevronRight className="w-4 h-4 ml-1" />
          </Link>
        </div>
        <div className="divide-y divide-gray-100">
          {recentTasks.length === 0 ? (
            <div className="p-8 text-center text-gray-500">
              <Activity className="w-12 h-12 mx-auto mb-3 text-gray-300" />
              <p>暂无任务</p>
              <Link
                to="/tasks"
                className="text-primary-600 hover:text-primary-700 font-medium mt-2 inline-block"
              >
                创建新任务
              </Link>
            </div>
          ) : (
            recentTasks.map((task) => (
              <Link
                key={task.id}
                to={`/tasks/${task.id}`}
                className="px-6 py-4 hover:bg-gray-50 transition-colors flex items-center justify-between"
              >
                <div className="flex items-center space-x-4">
                  <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center">
                    <FlaskConical className="w-5 h-5 text-primary-600" />
                  </div>
                  <div>
                    <p className="font-medium text-gray-800">{task.name}</p>
                    <p className="text-sm text-gray-500">
                      {task.enzyme_name || '未知酶'} · {task.qm_method}/{task.basis_set}
                    </p>
                  </div>
                </div>
                <div className="flex items-center space-x-4">
                  {task.progress > 0 && task.status !== 'completed' && (
                    <div className="text-right">
                      <p className="text-sm text-gray-600">{task.progress}%</p>
                      <div className="w-24 h-1.5 bg-gray-200 rounded-full mt-1">
                        <div
                          className="h-full bg-primary-500 rounded-full transition-all"
                          style={{ width: `${task.progress}%` }}
                        />
                      </div>
                    </div>
                  )}
                  {task.reaction_barrier && (
                    <span className="text-sm text-gray-600">
                      {task.reaction_barrier.toFixed(1)} kcal/mol
                    </span>
                  )}
                  <StatusBadge status={task.status} size="sm" />
                </div>
              </Link>
            ))
          )}
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
