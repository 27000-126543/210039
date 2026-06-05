import { useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { useAppStore } from './store';
import Layout from './components/Layout';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Tasks from './pages/Tasks';
import TaskDetail from './pages/TaskDetail';
import Approvals from './pages/Approvals';

const App = () => {
  const { setUser, setAuthenticated } = useAppStore();

  useEffect(() => {
    const userStr = localStorage.getItem('user');
    const token = localStorage.getItem('access_token');
    if (userStr && token) {
      try {
        const user = JSON.parse(userStr);
        setUser(user);
        setAuthenticated(true);
      } catch (e) {
        localStorage.removeItem('user');
        localStorage.removeItem('access_token');
      }
    }
  }, [setUser, setAuthenticated]);

  const isAuthenticated = useAppStore((state) => state.isAuthenticated);

  return (
    <Router>
      <Routes>
        <Route
          path="/login"
          element={
            isAuthenticated ? <Navigate to="/dashboard" replace /> : <Login />
          }
        />
        <Route
          path="/*"
          element={
            isAuthenticated ? (
              <Layout />
            ) : (
              <Navigate to="/login" replace />
            )
          }
        >
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="tasks" element={<Tasks />} />
          <Route path="tasks/:taskId" element={<TaskDetail />} />
          <Route path="approvals" element={<Approvals />} />
          <Route path="analysis" element={<div className="p-8">数据分析 - 开发中</div>} />
          <Route path="stats" element={<div className="p-8">统计看板 - 开发中</div>} />
          <Route path="published" element={<div className="p-8">公开数据库 - 开发中</div>} />
          <Route path="" element={<Navigate to="/dashboard" replace />} />
        </Route>
      </Routes>
    </Router>
  );
};

export default App;
