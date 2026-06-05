import { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  CheckSquare,
  XCircle,
  Clock,
  ChevronRight,
  ChevronLeft,
  Eye,
  FileText,
  RefreshCw,
  CheckCircle,
  Send,
  FlaskConical,
  Filter,
} from 'lucide-react';
import { approvalAPI, taskAPI } from '@/services/api';
import type { Task, ApprovalRecord } from '@/types';
import { StatusBadge } from '@/components/StatusBadge';

interface PendingTask extends Task {
  approval_status?: string;
  approval_level?: number;
}

const Approvals = () => {
  const [activeTab, setActiveTab] = useState<'pending' | 'history' | 'published'>('pending');
  const [pendingTasks, setPendingTasks] = useState<PendingTask[]>([]);
  const [publishedTasks, setPublishedTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [pageSize] = useState(10);
  const [approvalLevelFilter, setApprovalLevelFilter] = useState<number | ''>('');
  const navigate = useNavigate();

  const [selectedTask, setSelectedTask] = useState<PendingTask | null>(null);
  const [showApproveDialog, setShowApproveDialog] = useState(false);
  const [showRejectDialog, setShowRejectDialog] = useState(false);
  const [approvalComments, setApprovalComments] = useState('');
  const [rejectComments, setRejectComments] = useState('');
  const [actionLoading, setActionLoading] = useState(false);

  const [approvalHistory, setApprovalHistory] = useState<{
    task: PendingTask;
    records: ApprovalRecord[];
  }[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  useEffect(() => {
    if (activeTab === 'pending') {
      loadPendingApprovals();
    } else if (activeTab === 'published') {
      loadPublishedResults();
    } else if (activeTab === 'history') {
      loadApprovalHistory();
    }
  }, [activeTab, page, approvalLevelFilter]);

  const loadPendingApprovals = async () => {
    setLoading(true);
    try {
      const response = await approvalAPI.getPendingApprovals(
        page,
        pageSize,
        approvalLevelFilter || undefined
      );
      setPendingTasks(response.data.items);
      setTotal(response.data.total);
    } catch (err) {
      console.error('加载待审批任务失败', err);
    } finally {
      setLoading(false);
    }
  };

  const loadPublishedResults = async () => {
    setLoading(true);
    try {
      const response = await approvalAPI.getPublishedResults(page, pageSize);
      setPublishedTasks(response.data.items);
      setTotal(response.data.total);
    } catch (err) {
      console.error('加载已发布结果失败', err);
    } finally {
      setLoading(false);
    }
  };

  const loadApprovalHistory = async () => {
    setHistoryLoading(true);
    try {
      const response = await taskAPI.getTasks(1, 100, 'completed');
      const tasks = response.data.items.filter((t: any) =>
        t.approval_status && t.approval_status !== 'pending_level1'
      );

      const historyWithRecords: {
        task: PendingTask;
        records: ApprovalRecord[];
      }[] = [];

      for (const task of tasks) {
        try {
          const res = await approvalAPI.getApprovalHistory(task.id);
          if (res.data && res.data.length > 0) {
            historyWithRecords.push({
              task: task as PendingTask,
              records: res.data,
            });
          }
        } catch (e) {
          console.warn(`获取任务 ${task.id} 审批历史失败`);
        }
      }

      setApprovalHistory(historyWithRecords);
      setTotal(historyWithRecords.length);
    } catch (err) {
      console.error('加载审批历史失败', err);
    } finally {
      setHistoryLoading(false);
    }
  };

  const handleApprove = async () => {
    if (!selectedTask || actionLoading) return;

    setActionLoading(true);
    try {
      await approvalAPI.approveTask(
        selectedTask.id,
        approvalComments || undefined,
        undefined
      );
      setShowApproveDialog(false);
      setApprovalComments('');
      setSelectedTask(null);
      loadPendingApprovals();
    } catch (err) {
      console.error('审批失败', err);
      alert('审批失败，请重试');
    } finally {
      setActionLoading(false);
    }
  };

  const handleReject = async () => {
    if (!selectedTask || !rejectComments.trim() || actionLoading) return;

    setActionLoading(true);
    try {
      await approvalAPI.rejectTask(selectedTask.id, rejectComments, undefined);
      setShowRejectDialog(false);
      setRejectComments('');
      setSelectedTask(null);
      loadPendingApprovals();
    } catch (err) {
      console.error('驳回失败', err);
      alert('驳回失败，请重试');
    } finally {
      setActionLoading(false);
    }
  };

  const openApproveDialog = (task: PendingTask) => {
    setSelectedTask(task);
    setShowApproveDialog(true);
  };

  const openRejectDialog = (task: PendingTask) => {
    setSelectedTask(task);
    setShowRejectDialog(true);
  };

  const formatDateTime = (dateStr: string) => {
    return new Date(dateStr).toLocaleString('zh-CN');
  };

  const getApprovalLevelLabel = (level: number) => {
    return level === 1 ? '一级审批（计算化学家）' : '二级审批（实验生物学家）';
  };

  const totalPages = Math.ceil(total / pageSize);

  const TabButton = ({
    id,
    label,
    icon: Icon,
  }: {
    id: 'pending' | 'history' | 'published';
    label: string;
    icon: any;
  }) => (
    <button
      onClick={() => {
        setActiveTab(id);
        setPage(1);
      }}
      className={`flex items-center space-x-2 px-6 py-3 border-b-2 font-medium transition-colors ${
        activeTab === id
          ? 'border-primary-500 text-primary-600'
          : 'border-transparent text-gray-500 hover:text-gray-700'
      }`}
    >
      <Icon className="w-4 h-4" />
      <span>{label}</span>
    </button>
  );

  const TaskCard = ({
    task,
    showActions = false,
    showHistory = false,
    records = [],
  }: {
    task: PendingTask;
    showActions?: boolean;
    showHistory?: boolean;
    records?: ApprovalRecord[];
  }) => (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-5 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between">
        <div className="flex items-start space-x-4 flex-1">
          <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center flex-shrink-0">
            <FlaskConical className="w-5 h-5 text-primary-600" />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center space-x-2">
              <h3 className="font-semibold text-gray-800 truncate">{task.name}</h3>
              {task.approval_level && (
                <span className="px-2 py-0.5 bg-amber-100 text-amber-700 text-xs rounded-full">
                  {getApprovalLevelLabel(task.approval_level)}
                </span>
              )}
            </div>
            <div className="mt-1 text-sm text-gray-500 space-x-2">
              <span>{task.enzyme_name || '未知酶'}</span>
              <span>·</span>
              <span>
                {task.qm_method}/{task.basis_set}
              </span>
              {task.reaction_barrier && (
                <>
                  <span>·</span>
                  <span className="text-indigo-600">
                    势垒 {task.reaction_barrier.toFixed(1)} kcal/mol
                  </span>
                </>
              )}
            </div>
            {task.description && (
              <p className="mt-2 text-sm text-gray-600 line-clamp-2">
                {task.description}
              </p>
            )}
            {showHistory && records.length > 0 && (
              <div className="mt-3 space-y-2">
                <p className="text-sm font-medium text-gray-700">审批记录：</p>
                {records.map((record) => (
                  <div
                    key={record.id}
                    className="text-sm p-2 bg-gray-50 rounded-lg"
                  >
                    <div className="flex items-center justify-between">
                      <span
                        className={`font-medium ${
                          record.status === 'approved'
                            ? 'text-emerald-600'
                            : 'text-red-600'
                        }`}
                      >
                        {record.status === 'approved' ? '✓ 通过' : '✗ 驳回'}
                      </span>
                      <span className="text-xs text-gray-400">
                        {getApprovalLevelLabel(record.approval_level)}
                      </span>
                    </div>
                    {record.comments && (
                      <p className="mt-1 text-gray-600">{record.comments}</p>
                    )}
                    <p className="mt-1 text-xs text-gray-400">
                      {formatDateTime(record.created_at)}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
        <div className="flex flex-col items-end space-y-2 ml-4">
          <StatusBadge status={task.status} size="sm" />
          <span className="text-xs text-gray-400">
            {formatDateTime(task.created_at)}
          </span>
        </div>
      </div>

      {showActions && (
        <div className="mt-4 pt-4 border-t border-gray-100 flex items-center justify-between">
          <button
            onClick={() => navigate(`/tasks/${task.id}`)}
            className="flex items-center space-x-1 text-sm text-primary-600 hover:text-primary-700"
          >
            <Eye className="w-4 h-4" />
            <span>查看详情</span>
          </button>
          <div className="flex items-center space-x-3">
            <button
              onClick={() => openRejectDialog(task)}
              className="flex items-center space-x-1 px-4 py-2 border border-red-300 text-red-600 hover:bg-red-50 rounded-lg transition-colors text-sm font-medium"
            >
              <XCircle className="w-4 h-4" />
              <span>驳回</span>
            </button>
            <button
              onClick={() => openApproveDialog(task)}
              className="flex items-center space-x-1 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg transition-colors text-sm font-medium"
            >
              <CheckCircle className="w-4 h-4" />
              <span>通过</span>
            </button>
          </div>
        </div>
      )}

      {showActions && !records.length && (
        <div className="mt-3">
          <button
            onClick={async () => {
              try {
                const res = await approvalAPI.getApprovalHistory(task.id);
                if (res.data && res.data.length > 0) {
                  setApprovalHistory(prev => [
                    ...prev.filter((h) => h.task.id !== task.id),
                    { task, records: res.data },
                  ]);
                }
              } catch (e) {
                console.warn('获取审批历史失败');
              }
            }}
            className="text-xs text-gray-500 hover:text-gray-700"
          >
            查看审批历史
          </button>
        </div>
      )}
    </div>
  );

  if (loading || historyLoading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-10 h-10 border-4 border-primary-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-800">审批中心</h1>
        <button
          onClick={() => {
            if (activeTab === 'pending') loadPendingApprovals();
            else if (activeTab === 'published') loadPublishedResults();
            else loadApprovalHistory();
          }}
          className="flex items-center space-x-1 text-sm text-primary-600 hover:text-primary-700"
        >
          <RefreshCw className="w-4 h-4" />
          <span>刷新</span>
        </button>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-100">
        <div className="border-b border-gray-100">
          <nav className="flex">
            <TabButton id="pending" label="待审批" icon={Clock} />
            <TabButton id="history" label="审批历史" icon={FileText} />
            <TabButton id="published" label="已发布" icon={CheckSquare} />
          </nav>
        </div>

        {activeTab === 'pending' && (
          <div className="p-6">
            <div className="flex items-center justify-between mb-6">
              <div className="flex items-center space-x-3">
                <div className="relative">
                  <Filter className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                  <select
                    value={approvalLevelFilter}
                    onChange={(e) =>
                      setApprovalLevelFilter(
                        e.target.value ? Number(e.target.value) : ''
                      )
                    }
                    className="pl-10 pr-8 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent appearance-none bg-white text-sm"
                  >
                    <option value="">全部级别</option>
                    <option value="1">一级审批</option>
                    <option value="2">二级审批</option>
                  </select>
                </div>
              </div>
              <p className="text-sm text-gray-500">
                共 {total} 条待审批
              </p>
            </div>

            {pendingTasks.length === 0 ? (
              <div className="text-center py-16 text-gray-500">
                <CheckSquare className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-lg">暂无待审批任务</p>
                <p className="text-sm mt-1">所有任务已完成审批</p>
              </div>
            ) : (
              <div className="space-y-4">
                {pendingTasks.map((task) => (
                  <TaskCard key={task.id} task={task} showActions />
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === 'history' && (
          <div className="p-6">
            {approvalHistory.length === 0 ? (
              <div className="text-center py-16 text-gray-500">
                <FileText className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-lg">暂无审批历史</p>
                <p className="text-sm mt-1">已审批的任务将显示在这里</p>
              </div>
            ) : (
              <div className="space-y-4">
                {approvalHistory.map(({ task, records }) => (
                  <TaskCard
                    key={task.id}
                    task={task}
                    showHistory
                    records={records}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === 'published' && (
          <div className="p-6">
            <p className="text-sm text-gray-500 mb-6">
              共 {total} 条已发布结果
            </p>
            {publishedTasks.length === 0 ? (
              <div className="text-center py-16 text-gray-500">
                <CheckSquare className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-lg">暂无已发布结果</p>
                <p className="text-sm mt-1">
                  通过两级审批的任务将自动发布
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {publishedTasks.map((task) => (
                  <div
                    key={task.id}
                    className="bg-white rounded-xl shadow-sm border border-gray-100 p-5 hover:shadow-md transition-shadow"
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex items-start space-x-4 flex-1">
                        <div className="w-10 h-10 rounded-lg bg-emerald-100 flex items-center justify-center flex-shrink-0">
                          <FlaskConical className="w-5 h-5 text-emerald-600" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center space-x-2">
                            <Link
                              to={`/tasks/${task.id}`}
                              className="font-semibold text-gray-800 truncate hover:text-primary-600"
                            >
                              {task.name}
                            </Link>
                            <span className="px-2 py-0.5 bg-emerald-100 text-emerald-700 text-xs rounded-full">
                              已发布
                            </span>
                          </div>
                          <div className="mt-1 text-sm text-gray-500 space-x-2">
                            <span>{task.enzyme_name || '未知酶'}</span>
                            <span>·</span>
                            <span>
                              {task.qm_method}/{task.basis_set}
                            </span>
                            {task.reaction_barrier && (
                              <>
                                <span>·</span>
                                <span className="text-indigo-600">
                                  势垒 {task.reaction_barrier.toFixed(1)} kcal/mol
                                </span>
                              </>
                            )}
                          </div>
                        </div>
                      </div>
                      <div className="flex flex-col items-end space-y-2 ml-4">
                        <StatusBadge status={task.status} size="sm" />
                        <span className="text-xs text-gray-400">
                          {formatDateTime(task.created_at)}
                        </span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {totalPages > 1 && (
          <div className="flex items-center justify-between px-6 py-4 border-t border-gray-100">
            <p className="text-sm text-gray-500">
              共 {total} 条，第 {page} / {totalPages} 页
            </p>
            <div className="flex items-center space-x-2">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
                className="p-2 rounded-lg border border-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                let pageNum = i + 1;
                if (totalPages > 5 && page > 3) {
                  pageNum = page - 2 + i;
                }
                if (pageNum > totalPages) return null;
                return (
                  <button
                    key={pageNum}
                    onClick={() => setPage(pageNum)}
                    className={`w-9 h-9 rounded-lg font-medium transition-colors ${
                      page === pageNum
                        ? 'bg-primary-600 text-white'
                        : 'border border-gray-300 hover:bg-gray-50'
                    }`}
                  >
                    {pageNum}
                  </button>
                );
              })}
              <button
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
                className="p-2 rounded-lg border border-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>

      {showApproveDialog && selectedTask && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl w-full max-w-md">
            <div className="px-6 py-4 border-b border-gray-100">
              <h3 className="text-xl font-semibold text-gray-800">确认通过审批</h3>
            </div>
            <div className="p-6 space-y-4">
              <p className="text-gray-600">
                确定要通过任务「<span className="font-medium">{selectedTask.name}</span>」的审批吗？
              </p>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  审批意见（可选）
                </label>
                <textarea
                  value={approvalComments}
                  onChange={(e) => setApprovalComments(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none"
                  rows={3}
                  placeholder="请输入审批意见..."
                />
              </div>
            </div>
            <div className="px-6 py-4 border-t border-gray-100 flex justify-end space-x-3">
              <button
                onClick={() => {
                  setShowApproveDialog(false);
                  setApprovalComments('');
                  setSelectedTask(null);
                }}
                className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
              >
                取消
              </button>
              <button
                onClick={handleApprove}
                disabled={actionLoading}
                className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg transition-colors disabled:opacity-50 flex items-center space-x-2"
              >
                {actionLoading ? (
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                ) : (
                  <Send className="w-4 h-4" />
                )}
                <span>确认通过</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {showRejectDialog && selectedTask && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl w-full max-w-md">
            <div className="px-6 py-4 border-b border-gray-100">
              <h3 className="text-xl font-semibold text-gray-800">驳回审批</h3>
            </div>
            <div className="p-6 space-y-4">
              <p className="text-gray-600">
                请输入驳回任务「<span className="font-medium">{selectedTask.name}</span>」的原因：
              </p>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  驳回原因 <span className="text-red-500">*</span>
                </label>
                <textarea
                  value={rejectComments}
                  onChange={(e) => setRejectComments(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none"
                  rows={4}
                  placeholder="请详细说明驳回原因..."
                />
              </div>
            </div>
            <div className="px-6 py-4 border-t border-gray-100 flex justify-end space-x-3">
              <button
                onClick={() => {
                  setShowRejectDialog(false);
                  setRejectComments('');
                  setSelectedTask(null);
                }}
                className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
              >
                取消
              </button>
              <button
                onClick={handleReject}
                disabled={actionLoading || !rejectComments.trim()}
                className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors disabled:opacity-50 flex items-center space-x-2"
              >
                {actionLoading ? (
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                ) : (
                  <XCircle className="w-4 h-4" />
                )}
                <span>确认驳回</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Approvals;
