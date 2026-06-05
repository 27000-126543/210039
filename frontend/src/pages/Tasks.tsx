import { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Plus,
  Search,
  Filter,
  FlaskConical,
  ChevronLeft,
  ChevronRight,
  Upload,
  Download,
  X,
} from 'lucide-react';
import { taskAPI, fileAPI } from '@/services/api';
import type { Task, TaskStatus, QMMethod, BasisSet } from '@/types';
import { StatusBadge } from '@/components/StatusBadge';

const Tasks = () => {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showExportModal, setShowExportModal] = useState(false);
  const navigate = useNavigate();

  const [newTask, setNewTask] = useState({
    name: '',
    description: '',
    enzyme_name: '',
    enzyme_ec: '',
    reaction_type: '',
    qm_method: 'B3LYP' as QMMethod,
    basis_set: '6-31G(d)' as BasisSet,
    pdb_file: null as File | null,
  });
  const [uploadProgress, setUploadProgress] = useState(0);
  const [creating, setCreating] = useState(false);

  const [exportParams, setExportParams] = useState({
    enzyme_ec: '',
    reaction_type: '',
    start_date: '',
    end_date: '',
    export_format: 'json' as 'json' | 'csv',
  });

  useEffect(() => {
    loadTasks();
  }, [page, statusFilter]);

  const loadTasks = async () => {
    setLoading(true);
    try {
      const response = await taskAPI.getTasks(page, pageSize, statusFilter || undefined);
      setTasks(response.data.items);
      setTotal(response.data.total);
    } catch (err) {
      console.error('加载任务失败', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateTask = async () => {
    if (!newTask.name) return;
    if (!newTask.pdb_file) {
      alert('请上传PDB文件');
      return;
    }

    setCreating(true);
    try {
      const fileRes = await fileAPI.upload(newTask.pdb_file, setUploadProgress);
      
      const taskRes = await taskAPI.createTask({
        name: newTask.name,
        description: newTask.description,
        enzyme_name: newTask.enzyme_name,
        enzyme_ec: newTask.enzyme_ec,
        reaction_type: newTask.reaction_type,
        qm_method: newTask.qm_method,
        basis_set: newTask.basis_set,
        pdb_file_id: fileRes.data.id,
      });

      setShowCreateModal(false);
      setNewTask({
        name: '',
        description: '',
        enzyme_name: '',
        enzyme_ec: '',
        reaction_type: '',
        qm_method: 'B3LYP',
        basis_set: '6-31G(d)',
        pdb_file: null,
      });
      loadTasks();
      navigate(`/tasks/${taskRes.data.id}`);
    } catch (err) {
      console.error('创建任务失败', err);
      alert('创建任务失败，请重试');
    } finally {
      setCreating(false);
    }
  };

  const handleExport = async () => {
    try {
      await taskAPI.exportTasks({
        enzyme_ec: exportParams.enzyme_ec || undefined,
        reaction_type: exportParams.reaction_type || undefined,
        start_date: exportParams.start_date || undefined,
        end_date: exportParams.end_date || undefined,
        export_format: exportParams.export_format,
      });
      setShowExportModal(false);
    } catch (err) {
      console.error('导出失败', err);
      alert('导出失败，请重试');
    }
  };

  const filteredTasks = tasks.filter((task) =>
    task.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const totalPages = Math.ceil(total / pageSize);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <div className="relative">
            <Search className="w-5 h-5 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input
              type="text"
              placeholder="搜索任务..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent w-64"
            />
          </div>
          <div className="relative">
            <Filter className="w-5 h-5 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="pl-10 pr-8 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent appearance-none bg-white"
            >
              <option value="">全部状态</option>
              <option value="pending">待提交</option>
              <option value="active_site_detection">活性区划分</option>
              <option value="param_validation">参数校验</option>
              <option value="calculating">QM/MM计算中</option>
              <option value="reaction_scan">反应坐标扫描</option>
              <option value="completed">已完成</option>
              <option value="error">异常</option>
            </select>
          </div>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={() => setShowExportModal(true)}
            className="flex items-center space-x-2 px-4 py-2 border border-gray-300 text-gray-700 hover:bg-gray-50 rounded-lg transition-colors"
          >
            <Download className="w-5 h-5" />
            <span>导出数据</span>
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center space-x-2 px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>新建任务</span>
          </button>
        </div>
      </div>

      {/* Task List */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100">
        {loading ? (
          <div className="flex items-center justify-center h-96">
            <div className="w-10 h-10 border-4 border-primary-500 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : filteredTasks.length === 0 ? (
          <div className="p-12 text-center">
            <FlaskConical className="w-16 h-16 mx-auto mb-4 text-gray-300" />
            <p className="text-gray-500 mb-4">暂无任务</p>
            <button
              onClick={() => setShowCreateModal(true)}
              className="text-primary-600 hover:text-primary-700 font-medium"
            >
              创建第一个任务
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-100">
                <tr>
                  <th className="px-6 py-4 text-left text-sm font-medium text-gray-600">任务名称</th>
                  <th className="px-6 py-4 text-left text-sm font-medium text-gray-600">酶/反应</th>
                  <th className="px-6 py-4 text-left text-sm font-medium text-gray-600">QM方法</th>
                  <th className="px-6 py-4 text-left text-sm font-medium text-gray-600">状态</th>
                  <th className="px-6 py-4 text-left text-sm font-medium text-gray-600">势垒</th>
                  <th className="px-6 py-4 text-left text-sm font-medium text-gray-600">进度</th>
                  <th className="px-6 py-4 text-left text-sm font-medium text-gray-600">创建时间</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {filteredTasks.map((task) => (
                  <tr
                    key={task.id}
                    onClick={() => navigate(`/tasks/${task.id}`)}
                    className="hover:bg-gray-50 cursor-pointer transition-colors"
                  >
                    <td className="px-6 py-4">
                      <div className="font-medium text-gray-800">{task.name}</div>
                      {task.description && (
                        <div className="text-sm text-gray-500 truncate max-w-xs">
                          {task.description}
                        </div>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      <div className="text-sm text-gray-800">{task.enzyme_name || '-'}</div>
                      <div className="text-xs text-gray-500">{task.reaction_type || '-'}</div>
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600">
                      {task.qm_method}/{task.basis_set}
                    </td>
                    <td className="px-6 py-4">
                      <StatusBadge status={task.status as TaskStatus} size="sm" />
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600">
                      {task.reaction_barrier ? `${task.reaction_barrier.toFixed(1)} kcal/mol` : '-'}
                    </td>
                    <td className="px-6 py-4">
                      <div className="w-24">
                        <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                          <span>进度</span>
                          <span>{task.progress}%</span>
                        </div>
                        <div className="h-1.5 bg-gray-200 rounded-full">
                          <div
                            className="h-full bg-primary-500 rounded-full transition-all"
                            style={{ width: `${task.progress}%` }}
                          />
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-500">
                      {new Date(task.created_at).toLocaleDateString('zh-CN')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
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

      {/* Create Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
            <div className="px-6 py-4 border-b border-gray-100">
              <h2 className="text-xl font-semibold text-gray-800">新建模拟任务</h2>
            </div>
            <div className="p-6 space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  任务名称 *
                </label>
                <input
                  type="text"
                  value={newTask.name}
                  onChange={(e) => setNewTask({ ...newTask, name: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  placeholder="请输入任务名称"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">描述</label>
                <textarea
                  value={newTask.description}
                  onChange={(e) => setNewTask({ ...newTask, description: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none"
                  rows={3}
                  placeholder="请输入任务描述"
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">酶名称</label>
                  <input
                    type="text"
                    value={newTask.enzyme_name}
                    onChange={(e) => setNewTask({ ...newTask, enzyme_name: e.target.value })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                    placeholder="如：Chymotrypsin"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">EC编号</label>
                  <input
                    type="text"
                    value={newTask.enzyme_ec}
                    onChange={(e) => setNewTask({ ...newTask, enzyme_ec: e.target.value })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                    placeholder="如：3.4.21.1"
                  />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">反应类型</label>
                <input
                  type="text"
                  value={newTask.reaction_type}
                  onChange={(e) => setNewTask({ ...newTask, reaction_type: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  placeholder="如：亲核加成、水解、质子转移"
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">QM方法</label>
                  <select
                    value={newTask.qm_method}
                    onChange={(e) => setNewTask({ ...newTask, qm_method: e.target.value as QMMethod })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  >
                    <option value="HF">HF</option>
                    <option value="B3LYP">B3LYP</option>
                    <option value="PBE">PBE</option>
                    <option value="M06-2X">M06-2X</option>
                    <option value="wB97XD">wB97XD</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">基组</label>
                  <select
                    value={newTask.basis_set}
                    onChange={(e) => setNewTask({ ...newTask, basis_set: e.target.value as BasisSet })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  >
                    <option value="STO-3G">STO-3G</option>
                    <option value="3-21G">3-21G</option>
                    <option value="6-31G">6-31G</option>
                    <option value="6-31G(d)">6-31G(d)</option>
                    <option value="def2-SVP">def2-SVP</option>
                    <option value="def2-TZVP">def2-TZVP</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  PDB文件 *
                </label>
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-primary-400 transition-colors">
                  <input
                    type="file"
                    accept=".pdb"
                    onChange={(e) => setNewTask({ ...newTask, pdb_file: e.target.files?.[0] || null })}
                    className="hidden"
                    id="pdb-upload"
                  />
                  <label htmlFor="pdb-upload" className="cursor-pointer">
                    <Upload className="w-10 h-10 mx-auto text-gray-400 mb-2" />
                    {newTask.pdb_file ? (
                      <p className="text-sm text-gray-600">{newTask.pdb_file.name}</p>
                    ) : (
                      <>
                        <p className="text-sm text-gray-600">点击或拖拽上传PDB文件</p>
                        <p className="text-xs text-gray-400 mt-1">支持 .pdb 格式</p>
                      </>
                    )}
                  </label>
                </div>
                {creating && uploadProgress > 0 && (
                  <div className="mt-2">
                    <div className="h-2 bg-gray-200 rounded-full">
                      <div
                        className="h-full bg-primary-500 rounded-full transition-all"
                        style={{ width: `${uploadProgress}%` }}
                      />
                    </div>
                    <p className="text-xs text-gray-500 mt-1 text-right">{uploadProgress}%</p>
                  </div>
                )}
              </div>
            </div>
            <div className="px-6 py-4 border-t border-gray-100 flex justify-end space-x-3">
              <button
                onClick={() => setShowCreateModal(false)}
                className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
              >
                取消
              </button>
              <button
                onClick={handleCreateTask}
                disabled={creating || !newTask.name}
                className="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {creating ? '创建中...' : '创建任务'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Export Modal */}
      {showExportModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl w-full max-w-lg">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
              <h2 className="text-xl font-semibold text-gray-800">导出数据</h2>
              <button
                onClick={() => setShowExportModal(false)}
                className="p-1 hover:bg-gray-100 rounded-lg transition-colors"
              >
                <X className="w-5 h-5 text-gray-500" />
              </button>
            </div>
            <div className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    酶EC编号
                  </label>
                  <input
                    type="text"
                    value={exportParams.enzyme_ec}
                    onChange={(e) => setExportParams({ ...exportParams, enzyme_ec: e.target.value })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                    placeholder="如：3.4.21.1"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    反应类型
                  </label>
                  <input
                    type="text"
                    value={exportParams.reaction_type}
                    onChange={(e) => setExportParams({ ...exportParams, reaction_type: e.target.value })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                    placeholder="如：水解"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    开始日期
                  </label>
                  <input
                    type="date"
                    value={exportParams.start_date}
                    onChange={(e) => setExportParams({ ...exportParams, start_date: e.target.value })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    结束日期
                  </label>
                  <input
                    type="date"
                    value={exportParams.end_date}
                    onChange={(e) => setExportParams({ ...exportParams, end_date: e.target.value })}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  导出格式
                </label>
                <div className="flex items-center space-x-4">
                  <label className="flex items-center space-x-2 cursor-pointer">
                    <input
                      type="radio"
                      name="export_format"
                      value="json"
                      checked={exportParams.export_format === 'json'}
                      onChange={(e) => setExportParams({ ...exportParams, export_format: e.target.value as 'json' | 'csv' })}
                      className="text-primary-600 focus:ring-primary-500"
                    />
                    <span className="text-sm text-gray-700">JSON (含能量曲线和日志)</span>
                  </label>
                  <label className="flex items-center space-x-2 cursor-pointer">
                    <input
                      type="radio"
                      name="export_format"
                      value="csv"
                      checked={exportParams.export_format === 'csv'}
                      onChange={(e) => setExportParams({ ...exportParams, export_format: e.target.value as 'json' | 'csv' })}
                      className="text-primary-600 focus:ring-primary-500"
                    />
                    <span className="text-sm text-gray-700">CSV (摘要数据)</span>
                  </label>
                </div>
              </div>
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                <p className="text-sm text-blue-700">
                  <strong>提示：</strong>导出数据包含已完成任务的原始轨迹和能量数据。
                  JSON格式包含完整的能量曲线和计算日志，CSV格式为摘要数据。
                </p>
              </div>
            </div>
            <div className="px-6 py-4 border-t border-gray-100 flex justify-end space-x-3">
              <button
                onClick={() => setShowExportModal(false)}
                className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
              >
                取消
              </button>
              <button
                onClick={handleExport}
                className="flex items-center space-x-2 px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg transition-colors"
              >
                <Download className="w-4 h-4" />
                <span>导出</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Tasks;
