import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  Play,
  Download,
  FileText,
  Activity,
  Zap,
  LineChart,
  Atom,
  AlertTriangle,
  CheckCircle,
  Clock,
  RefreshCw,
} from 'lucide-react';
import { taskAPI } from '@/services/api';
import type { TaskDetail, ComputationLog, AdjustmentLog, EnergyProfilePoint, MutationRecommendation } from '@/types';
import { StatusBadge } from '@/components/StatusBadge';
import {
  LineChart as RechartsLineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';

const TaskDetail = () => {
  const { taskId } = useParams<{ taskId: string }>();
  const navigate = useNavigate();
  const [task, setTask] = useState<TaskDetail | null>(null);
  const [logs, setLogs] = useState<ComputationLog[]>([]);
  const [adjustments, setAdjustments] = useState<AdjustmentLog[]>([]);
  const [energyProfile, setEnergyProfile] = useState<EnergyProfilePoint[]>([]);
  const [mutations, setMutations] = useState<MutationRecommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'overview' | 'logs' | 'energy' | 'mutations'>('overview');

  useEffect(() => {
    if (taskId) {
      loadTaskData();
      const interval = setInterval(loadTaskData, 5000);
      return () => clearInterval(interval);
    }
  }, [taskId]);

  const loadTaskData = async () => {
    if (!taskId) return;
    try {
      const [taskRes, logsRes, adjustmentsRes, energyRes, mutationsRes] = await Promise.all([
        taskAPI.getTask(taskId),
        taskAPI.getTaskLogs(taskId),
        taskAPI.getTaskAdjustments(taskId),
        taskAPI.getEnergyProfile(taskId),
        taskAPI.getMutationRecommendations(taskId),
      ]);
      setTask(taskRes.data);
      setLogs(logsRes.data);
      setAdjustments(adjustmentsRes.data);
      setEnergyProfile(energyRes.data);
      setMutations(mutationsRes.data);
    } catch (err) {
      console.error('加载任务详情失败', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitTask = async () => {
    if (!taskId) return;
    try {
      await taskAPI.submitTask(taskId);
      loadTaskData();
    } catch (err) {
      console.error('提交任务失败', err);
    }
  };

  const handleGenerateMutations = async () => {
    if (!taskId) return;
    try {
      await taskAPI.generateMutations(taskId);
      loadTaskData();
    } catch (err) {
      console.error('生成突变推荐失败', err);
    }
  };

  if (loading || !task) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-10 h-10 border-4 border-primary-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  const statusSteps = [
    { status: 'pending', label: '待提交', icon: Clock },
    { status: 'active_site_detection', label: '活性区划分', icon: Atom },
    { status: 'param_validation', label: '参数校验', icon: CheckCircle },
    { status: 'calculating', label: 'QM/MM计算', icon: Activity },
    { status: 'reaction_scan', label: '反应坐标扫描', icon: LineChart },
    { status: 'completed', label: '完成', icon: CheckCircle },
  ];

  const currentStepIndex = statusSteps.findIndex((s) => s.status === task.status);
  const isError = task.status === 'error';

  const formatDateTime = (dateStr: string) => {
    return new Date(dateStr).toLocaleString('zh-CN');
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <button
            onClick={() => navigate('/tasks')}
            className="p-2 rounded-lg hover:bg-gray-100 transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-800">{task.name}</h1>
            {task.description && (
              <p className="text-gray-500 mt-1">{task.description}</p>
            )}
          </div>
        </div>
        <div className="flex items-center space-x-3">
          <StatusBadge status={task.status as any} />
          {task.status === 'pending' && (
            <button
              onClick={handleSubmitTask}
              className="flex items-center space-x-2 px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg transition-colors"
            >
              <Play className="w-4 h-4" />
              <span>提交计算</span>
            </button>
          )}
          {task.status === 'completed' && !mutations.length && (
            <button
              onClick={handleGenerateMutations}
              className="flex items-center space-x-2 px-4 py-2 bg-violet-600 hover:bg-violet-700 text-white rounded-lg transition-colors"
            >
              <Zap className="w-4 h-4" />
              <span>生成突变推荐</span>
            </button>
          )}
        </div>
      </div>

      {/* Status Progress */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        <h2 className="text-lg font-semibold text-gray-800 mb-6">计算进度</h2>
        <div className="relative">
          <div className="flex items-center justify-between">
            {statusSteps.map((step, index) => {
              const Icon = step.icon;
              const isCompleted = index < currentStepIndex || (index === currentStepIndex && task.status === 'completed');
              const isCurrent = index === currentStepIndex && task.status !== 'completed' && !isError;
              const isErrorStep = isError && index === currentStepIndex;

              return (
                <div key={step.status} className="flex flex-col items-center relative flex-1">
                  <div
                    className={`w-12 h-12 rounded-full flex items-center justify-center z-10 ${
                      isCompleted
                        ? 'bg-emerald-500 text-white'
                        : isCurrent
                        ? 'bg-primary-500 text-white animate-pulse'
                        : isErrorStep
                        ? 'bg-red-500 text-white'
                        : 'bg-gray-200 text-gray-500'
                    }`}
                  >
                    {isCompleted ? (
                      <CheckCircle className="w-6 h-6" />
                    ) : isErrorStep ? (
                      <AlertTriangle className="w-6 h-6" />
                    ) : (
                      <Icon className="w-6 h-6" />
                    )}
                  </div>
                  <p
                    className={`mt-2 text-sm font-medium ${
                      isCompleted || isCurrent ? 'text-gray-800' : 'text-gray-400'
                    }`}
                  >
                    {step.label}
                  </p>
                  {index < statusSteps.length - 1 && (
                    <div
                      className={`absolute top-6 left-1/2 w-full h-0.5 ${
                        index < currentStepIndex ? 'bg-emerald-500' : 'bg-gray-200'
                      }`}
                    />
                  )}
                </div>
              );
            })}
          </div>
        </div>
        {isError && task.error_message && (
          <div className="mt-6 p-4 bg-red-50 border border-red-200 rounded-lg">
            <div className="flex items-start space-x-3">
              <AlertTriangle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-medium text-red-800">计算异常</p>
                <p className="text-sm text-red-600 mt-1">{task.error_message}</p>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100">
        <div className="border-b border-gray-100">
          <nav className="flex">
            {[
              { id: 'overview', label: '概览', icon: FileText },
              { id: 'logs', label: '计算日志', icon: Activity },
              { id: 'energy', label: '能量曲线', icon: LineChart },
              { id: 'mutations', label: '突变推荐', icon: Zap },
            ].map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id as any)}
                  className={`flex items-center space-x-2 px-6 py-4 border-b-2 font-medium transition-colors ${
                    activeTab === tab.id
                      ? 'border-primary-500 text-primary-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{tab.label}</span>
                  {tab.id === 'adjustments' && adjustments.length > 0 && (
                    <span className="bg-amber-100 text-amber-700 text-xs px-2 py-0.5 rounded-full">
                      {adjustments.length}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="p-6">
          {activeTab === 'overview' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* Basic Info */}
              <div>
                <h3 className="text-lg font-semibold text-gray-800 mb-4">基本信息</h3>
                <div className="space-y-3">
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">酶名称</span>
                    <span className="font-medium">{task.enzyme_name || '-'}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">EC编号</span>
                    <span className="font-medium">{task.enzyme_ec || '-'}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">反应类型</span>
                    <span className="font-medium">{task.reaction_type || '-'}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">QM方法</span>
                    <span className="font-medium">{task.qm_method}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">基组</span>
                    <span className="font-medium">{task.basis_set}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">创建人</span>
                    <span className="font-medium">{task.username || '-'}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">创建时间</span>
                    <span className="font-medium">{formatDateTime(task.created_at)}</span>
                  </div>
                </div>
              </div>

              {/* Results */}
              <div>
                <h3 className="text-lg font-semibold text-gray-800 mb-4">计算结果</h3>
                <div className="space-y-3">
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">反应势垒</span>
                    <span className="font-medium">
                      {task.reaction_barrier ? `${task.reaction_barrier.toFixed(2)} kcal/mol` : '-'}
                    </span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">反应能量</span>
                    <span className="font-medium">
                      {task.reaction_energy ? `${task.reaction_energy.toFixed(2)} kcal/mol` : '-'}
                    </span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">计算耗时</span>
                    <span className="font-medium">
                      {task.computation_time ? `${task.computation_time.toFixed(2)} 小时` : '-'}
                    </span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">QM区域残基数</span>
                    <span className="font-medium">{task.active_site_residues?.length || 0}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-100">
                    <span className="text-gray-500">当前进度</span>
                    <span className="font-medium">{task.progress}%</span>
                  </div>
                </div>

                {task.active_site_residues && task.active_site_residues.length > 0 && (
                  <div className="mt-6">
                    <h4 className="text-sm font-medium text-gray-700 mb-2">活性位点残基</h4>
                    <div className="flex flex-wrap gap-2">
                      {task.active_site_residues.map((residue, idx) => (
                        <span
                          key={idx}
                          className="px-3 py-1 bg-indigo-100 text-indigo-700 rounded-full text-sm"
                        >
                          {residue}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {activeTab === 'logs' && (
            <div className="space-y-4">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-gray-800">计算日志</h3>
                <button
                  onClick={loadTaskData}
                  className="flex items-center space-x-1 text-sm text-primary-600 hover:text-primary-700"
                >
                  <RefreshCw className="w-4 h-4" />
                  <span>刷新</span>
                </button>
              </div>
              <div className="bg-gray-900 rounded-lg p-4 max-h-96 overflow-y-auto font-mono text-sm">
                {logs.length === 0 ? (
                  <p className="text-gray-500">暂无日志</p>
                ) : (
                  logs.map((log) => (
                    <div key={log.id} className="mb-2">
                      <span className="text-gray-500">[{new Date(log.created_at).toLocaleTimeString()}]</span>{' '}
                      <span className="text-emerald-400">[{log.log_type}]</span>{' '}
                      <span className="text-gray-300">{log.message}</span>
                      {log.metrics && (
                        <div className="mt-1 ml-4 text-gray-400">
                          {Object.entries(log.metrics).map(([key, value]) => (
                            <span key={key} className="mr-4">
                              {key}: {Number(value).toFixed(4)}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {activeTab === 'energy' && (
            <div className="space-y-6">
              <h3 className="text-lg font-semibold text-gray-800">自由能曲线</h3>
              {energyProfile.length === 0 ? (
                <div className="text-center py-12 text-gray-500">
                  <LineChart className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                  <p>暂无能量数据</p>
                </div>
              ) : (
                <div className="h-96">
                  <ResponsiveContainer width="100%" height="100%">
                    <RechartsLineChart data={energyProfile}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                      <XAxis
                        dataKey="reaction_coordinate"
                        label={{ value: '反应坐标', position: 'insideBottom', offset: -5 }}
                        stroke="#6b7280"
                      />
                      <YAxis
                        label={{ value: '自由能 (kcal/mol)', angle: -90, position: 'insideLeft' }}
                        stroke="#6b7280"
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#fff',
                          border: '1px solid #e5e7eb',
                          borderRadius: '8px',
                        }}
                        formatter={(value: number) => value.toFixed(2)}
                      />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="energy"
                        name="能量"
                        stroke="#3b82f6"
                        strokeWidth={2}
                        dot={{ fill: '#3b82f6', r: 4 }}
                        activeDot={{ r: 6 }}
                      />
                    </RechartsLineChart>
                  </ResponsiveContainer>
                </div>
              )}

              {adjustments.length > 0 && (
                <div className="mt-8">
                  <h3 className="text-lg font-semibold text-gray-800 mb-4">参数调整记录</h3>
                  <div className="space-y-3">
                    {adjustments.map((adj) => (
                      <div
                        key={adj.id}
                        className="p-4 bg-amber-50 border border-amber-200 rounded-lg"
                      >
                        <div className="flex items-start justify-between">
                          <div>
                            <p className="font-medium text-amber-800">
                              {adj.adjustment_type === 'basis_set' ? '基组升级' : 'QM区域扩展'}
                            </p>
                            <p className="text-sm text-amber-600 mt-1">
                              {adj.old_value} → {adj.new_value}
                            </p>
                            <p className="text-sm text-amber-700 mt-2">{adj.reason}</p>
                          </div>
                          <span className="text-xs text-amber-500">
                            {formatDateTime(adj.created_at)}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {activeTab === 'mutations' && (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <h3 className="text-lg font-semibold text-gray-800">点突变推荐</h3>
                {task.status === 'completed' && (
                  <button
                    onClick={handleGenerateMutations}
                    className="flex items-center space-x-2 text-sm text-primary-600 hover:text-primary-700"
                  >
                    <RefreshCw className="w-4 h-4" />
                    <span>重新生成</span>
                  </button>
                )}
              </div>
              {mutations.length === 0 ? (
                <div className="text-center py-12 text-gray-500">
                  <Zap className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                  <p className="mb-2">暂无突变推荐</p>
                  {task.status === 'completed' && (
                    <button
                      onClick={handleGenerateMutations}
                      className="text-primary-600 hover:text-primary-700 font-medium"
                    >
                      生成突变推荐
                    </button>
                  )}
                  {task.status !== 'completed' && (
                    <p className="text-sm">任务完成后可生成突变推荐</p>
                  )}
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-4 py-3 text-left text-sm font-medium text-gray-600">残基位置</th>
                        <th className="px-4 py-3 text-left text-sm font-medium text-gray-600">原始残基</th>
                        <th className="px-4 py-3 text-left text-sm font-medium text-gray-600">突变残基</th>
                        <th className="px-4 py-3 text-left text-sm font-medium text-gray-600">预计势垒降低</th>
                        <th className="px-4 py-3 text-left text-sm font-medium text-gray-600">置信度</th>
                        <th className="px-4 py-3 text-left text-sm font-medium text-gray-600">推荐理由</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {mutations.map((mutation) => (
                        <tr key={mutation.id} className="hover:bg-gray-50">
                          <td className="px-4 py-3 font-medium">
                            {mutation.chain} {mutation.sequence}
                          </td>
                          <td className="px-4 py-3">
                            <span className="px-2 py-1 bg-red-100 text-red-700 rounded text-sm">
                              {mutation.original_residue}
                            </span>
                          </td>
                          <td className="px-4 py-3">
                            <span className="px-2 py-1 bg-emerald-100 text-emerald-700 rounded text-sm">
                              {mutation.mutated_residue}
                            </span>
                          </td>
                          <td className="px-4 py-3 font-medium text-emerald-600">
                            -{mutation.predicted_barrier_reduction.toFixed(2)} kcal/mol
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex items-center space-x-2">
                              <div className="w-20 h-2 bg-gray-200 rounded-full">
                                <div
                                  className="h-full bg-violet-500 rounded-full"
                                  style={{ width: `${mutation.confidence_score * 100}%` }}
                                />
                              </div>
                              <span className="text-sm text-gray-600">
                                {(mutation.confidence_score * 100).toFixed(0)}%
                              </span>
                            </div>
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-600 max-w-xs">
                            {mutation.reasoning}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default TaskDetail;
