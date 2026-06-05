# QM/MM混合模拟平台 - 技术架构文档

## 1. 系统架构总览

### 1.1 架构图
```mermaid
graph TD
    subgraph "前端层 (Frontend)"
        A[React SPA] --> B[API Gateway]
        A --> C[WebSocket实时推送]
        D[3Dmol.js可视化] --> A
        E[Plotly图表] --> A
    end

    subgraph "应用服务层 (Backend)"
        F[FastAPI应用服务] --> G[用户认证模块]
        F --> H[任务管理模块]
        F --> I[文件管理模块]
        F --> J[审批工作流模块]
        F --> K[数据导出模块]
        F --> L[统计看板模块]
    end

    subgraph "计算引擎层 (Computation)"
        M[任务调度器 Celery] --> N[工作节点1]
        M --> O[工作节点2]
        M --> P[工作节点N]
        Q[QM/MM计算引擎] --> R[Gaussian/ORCA]
        Q --> S[Amber/GROMACS]
        T[自适应调整引擎] --> Q
        U[智能推荐引擎] --> V[突变位点分析]
    end

    subgraph "数据存储层 (Storage)"
        W[(PostgreSQL)] --> X[业务数据]
        Y[(Redis)] --> Z[缓存/会话]
        AA[MinIO对象存储] --> AB[PDB文件/轨迹]
        AC[Elasticsearch] --> AD[日志/搜索]
    end

    subgraph "消息中间件"
        AE[RabbitMQ] --> M
        AF[WebSocket] --> C
    end
```

### 1.2 技术栈选型

| 层级 | 技术选型 | 版本 | 说明 |
|------|---------|------|------|
| 前端框架 | React + TypeScript | 18.x | 组件化开发 |
| 状态管理 | Redux Toolkit | 1.9+ | 全局状态管理 |
| UI组件 | Ant Design | 5.x | 企业级组件库 |
| 3D可视化 | 3Dmol.js | 2.0+ | 分子结构渲染 |
| 图表库 | Plotly.js + D3.js | 2.x/7.x | 科学计算可视化 |
| 后端框架 | FastAPI | 0.100+ | 高性能异步API |
| 任务队列 | Celery + RabbitMQ | 5.x | 分布式任务调度 |
| 数据库 | PostgreSQL | 14+ | 关系型数据存储 |
| 缓存 | Redis | 7.x | 缓存和会话管理 |
| 对象存储 | MinIO | RELEASE.2023+ | 文件存储 |
| 计算引擎 | Gaussian, ORCA, Amber | 16/5.0/20 | QM/MM计算 |
| 容器化 | Docker + Kubernetes | 20.10+ | 部署编排 |

## 2. 目录结构

### 2.1 后端目录结构
```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI入口
│   ├── config.py               # 配置管理
│   ├── api/                    # API路由
│   │   ├── __init__.py
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py         # 认证接口
│   │   │   ├── tasks.py        # 任务接口
│   │   │   ├── files.py        # 文件接口
│   │   │   ├── approval.py     # 审批接口
│   │   │   ├── analysis.py     # 分析接口
│   │   │   └── stats.py        # 统计接口
│   │   └── deps.py             # 依赖注入
│   ├── core/                   # 核心模块
│   │   ├── __init__.py
│   │   ├── security.py         # 安全相关
│   │   ├── websocket.py        # WebSocket管理
│   │   └── exceptions.py       # 异常处理
│   ├── models/                 # 数据模型
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── task.py
│   │   ├── file.py
│   │   ├── approval.py
│   │   └── simulation.py
│   ├── schemas/                # Pydantic模型
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── task.py
│   │   └── common.py
│   ├── services/               # 业务逻辑
│   │   ├── __init__.py
│   │   ├── task_service.py
│   │   ├── pdb_service.py
│   │   ├── qmmm_service.py
│   │   ├── approval_service.py
│   │   └── recommendation_service.py
│   ├── workers/                # Celery任务
│   │   ├── __init__.py
│   │   ├── celery_app.py
│   │   ├── simulation_tasks.py
│   │   └── analysis_tasks.py
│   ├── engine/                 # 计算引擎
│   │   ├── __init__.py
│   │   ├── qmmm_engine.py
│   │   ├── active_site_detection.py
│   │   ├── adaptive_engine.py
│   │   └── energy_analysis.py
│   ├── db/                     # 数据库
│   │   ├── __init__.py
│   │   ├── base.py
│   │   └── session.py
│   └── utils/                  # 工具函数
│       ├── __init__.py
│       ├── file_utils.py
│       └── pdb_parser.py
├── tests/                      # 测试
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

### 2.2 前端目录结构
```
frontend/
├── public/
├── src/
│   ├── __init__.py
│   ├── main.tsx
│   ├── App.tsx
│   ├── assets/
│   ├── components/             # 通用组件
│   │   ├── Layout/
│   │   ├── MoleculeViewer/     # 3D分子查看器
│   │   ├── EnergyChart/        # 能量图表
│   │   ├── StatusBadge/        # 状态标签
│   │   └── FileUpload/         # 文件上传
│   ├── pages/                  # 页面
│   │   ├── Dashboard/          # 仪表板
│   │   ├── TaskList/           # 任务列表
│   │   ├── TaskDetail/         # 任务详情
│   │   ├── NewTask/            # 新建任务
│   │   ├── Approval/           # 审批中心
│   │   ├── Statistics/         # 统计看板
│   │   └── Settings/           # 设置
│   ├── store/                  # Redux状态
│   │   ├── index.ts
│   │   ├── slices/
│   │   │   ├── auth.ts
│   │   │   ├── task.ts
│   │   │   └── notification.ts
│   ├── services/               # API服务
│   │   ├── api.ts
│   │   ├── auth.ts
│   │   ├── task.ts
│   │   └── websocket.ts
│   ├── types/                  # TypeScript类型
│   ├── utils/                  # 工具函数
│   └── styles/                 # 全局样式
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## 3. 核心模块设计

### 3.1 任务状态管理模块

**状态枚举定义**：
```python
from enum import Enum

class TaskStatus(str, Enum):
    PENDING = "pending"                    # 待提交
    ACTIVE_SITE_DETECTION = "active_site_detection"  # 活性区划分
    PARAM_VALIDATION = "param_validation"  # 参数校验
    CALCULATING = "calculating"            # QM/MM计算中
    REACTION_SCAN = "reaction_scan"        # 反应坐标扫描
    COMPLETED = "completed"                # 完成
    ERROR = "error"                        # 异常
```

**状态机实现**：
```python
class TaskStateMachine:
    transitions = {
        "pending": ["active_site_detection", "cancelled"],
        "active_site_detection": ["param_validation", "error"],
        "param_validation": ["calculating", "pending"],
        "calculating": ["reaction_scan", "error"],
        "reaction_scan": ["completed", "calculating", "error"],
        "completed": ["approved_level1", "rejected"],
        "error": ["pending", "cancelled"]
    }
```

### 3.2 活性位点识别与QM/MM划分引擎

**算法流程**：
1. 解析PDB文件，识别配体/底物
2. 计算底物与蛋白残基的距离矩阵
3. 选择底物周围6Å内的残基作为活性位点候选
4. 识别催化残基（基于文献/保守性分析）
5. 划分QM区域（底物+催化残基+关键水分子）
6. 构建link atom处理边界

**核心数据结构**：
```python
class QMRegion:
    atoms: List[Atom]
    residues: List[Residue]
    basis_set: str
    method: str
    link_atoms: List[LinkAtom]

class MMRegion:
    atoms: List[Atom]
    force_field: str
    solvent_model: str
```

### 3.3 自适应计算调整引擎

**监控指标阈值**：
```python
MONITOR_THRESHOLDS = {
    "energy_gradient": 0.0003,      # Hartree/Bohr
    "boundary_force_error": 0.5,    # kcal/mol·Å
    "scf_iterations": 50,
    "reaction_barrier": 30.0        # kcal/mol（可配置）
}
```

**基组升级序列**：
```python
BASIS_SET_LEVELS = [
    "STO-3G",
    "3-21G",
    "6-31G",
    "6-31G(d)",
    "def2-SVP",
    "def2-TZVP"
]
```

**调整策略实现**：
```python
class AdaptiveEngine:
    def check_and_adjust(self, task_id: str, metrics: ComputationMetrics):
        adjustments = []
        
        if metrics.boundary_error > THRESHOLDS["boundary_force_error"]:
            new_region = self._expand_qm_region(task_id, expansion_radius=2.0)
            adjustments.append({"type": "qm_expansion", "new_region": new_region})
            
        if metrics.reaction_barrier > THRESHOLDS["reaction_barrier"]:
            new_basis = self._upgrade_basis_set(task_id)
            adjustments.append({"type": "basis_upgrade", "new_basis": new_basis})
            
        return adjustments
```

### 3.4 智能推荐引擎

**特征工程**：
- 残基对过渡态的能量贡献（EDA分析）
- 残基与底物的距离
- 残基保守性评分
- 残基电荷/疏水性特征

**推荐算法**：
```python
class MutationRecommender:
    def __init__(self):
        self.model = self._load_pretrained_model()
        self.feature_extractor = EnergyDecompositionAnalyzer()
        
    def recommend_mutations(self, task_result: SimulationResult) -> List[MutationRecommendation]:
        features = self.feature_extractor.extract_features(task_result)
        predictions = self.model.predict(features)
        
        return self._rank_and_filter(predictions, task_result)
```

### 3.5 审批工作流模块

**审批状态**：
```python
class ApprovalStatus(str, Enum):
    PENDING_LEVEL1 = "pending_level1"      # 待计算化学家审核
    APPROVED_LEVEL1 = "approved_level1"    # 一级审核通过
    REJECTED_LEVEL1 = "rejected_level1"    # 一级审核驳回
    PENDING_LEVEL2 = "pending_level2"      # 待生物学家验证
    APPROVED_LEVEL2 = "approved_level2"    # 二级审核通过
    REJECTED_LEVEL2 = "rejected_level2"    # 二级审核驳回
    PUBLISHED = "published"                # 已发布
```

### 3.6 课题组异常监控机制

**监控逻辑**：
```python
class GroupMonitor:
    CONSECUTIVE_ERROR_THRESHOLD = 3
    
    def check_group_status(self, group_id: str) -> GroupStatus:
        recent_errors = self._get_recent_boundary_errors(group_id, limit=3)
        
        if len(recent_errors) >= self.CONSECUTIVE_ERROR_THRESHOLD:
            self._suspend_group_tasks(group_id)
            self._notify_group_leader(group_id)
            return GroupStatus.SUSPENDED
            
        return GroupStatus.ACTIVE
```

## 4. 数据库设计

### 4.1 核心表结构

**用户与课题组表**：
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL, -- admin, chemist, biologist, leader
    group_id UUID REFERENCES research_groups(id),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE research_groups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    leader_id UUID REFERENCES users(id),
    status VARCHAR(20) DEFAULT 'active',
    consecutive_errors INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW()
);
```

**任务表**：
```sql
CREATE TABLE simulation_tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(200) NOT NULL,
    user_id UUID REFERENCES users(id),
    group_id UUID REFERENCES research_groups(id),
    status VARCHAR(30) DEFAULT 'pending',
    pdb_file_id UUID REFERENCES files(id),
    enzyme_ec VARCHAR(20),
    reaction_type VARCHAR(50),
    qm_method VARCHAR(50) DEFAULT 'B3LYP',
    basis_set VARCHAR(50) DEFAULT '6-31G(d)',
    qm_region JSONB,
    mm_region JSONB,
    reaction_barrier FLOAT,
    computation_time FLOAT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

**计算日志与调整记录表**：
```sql
CREATE TABLE computation_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID REFERENCES simulation_tasks(id),
    step VARCHAR(50),
    energy_gradient FLOAT,
    boundary_error FLOAT,
    scf_converged BOOLEAN,
    current_energy FLOAT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE adjustment_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID REFERENCES simulation_tasks(id),
    adjustment_type VARCHAR(30), -- basis_upgrade, qm_expansion
    old_value VARCHAR(100),
    new_value VARCHAR(100),
    reason TEXT,
    metrics_before JSONB,
    metrics_after JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);
```

**审批记录表**：
```sql
CREATE TABLE approval_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID REFERENCES simulation_tasks(id),
    approver_id UUID REFERENCES users(id),
    approval_level INT, -- 1 or 2
    status VARCHAR(20),
    comments TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
```

**突变推荐表**：
```sql
CREATE TABLE mutation_recommendations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID REFERENCES simulation_tasks(id),
    residue_position INT,
    original_aa VARCHAR(1),
    suggested_aa VARCHAR(1),
    predicted_barrier_reduction FLOAT,
    confidence_score FLOAT,
    rationale TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
```

## 5. API接口设计

### 5.1 认证接口
```
POST   /api/v1/auth/login
POST   /api/v1/auth/register
POST   /api/v1/auth/refresh
GET    /api/v1/auth/me
```

### 5.2 任务接口
```
GET    /api/v1/tasks
POST   /api/v1/tasks
GET    /api/v1/tasks/{id}
PUT    /api/v1/tasks/{id}
DELETE /api/v1/tasks/{id}
POST   /api/v1/tasks/{id}/submit
POST   /api/v1/tasks/{id}/cancel
GET    /api/v1/tasks/{id}/status
GET    /api/v1/tasks/{id}/logs
```

### 5.3 文件接口
```
POST   /api/v1/files/upload
GET    /api/v1/files/{id}
DELETE /api/v1/files/{id}
GET    /api/v1/files/{id}/download
```

### 5.4 分析接口
```
GET    /api/v1/analysis/{task_id}/energy-profile
GET    /api/v1/analysis/{task_id}/trajectory
GET    /api/v1/analysis/{task_id}/mutations
GET    /api/v1/analysis/{task_id}/structure
```

### 5.5 审批接口
```
GET    /api/v1/approvals/pending
POST   /api/v1/approvals/{task_id}/approve
POST   /api/v1/approvals/{task_id}/reject
GET    /api/v1/approvals/{task_id}/history
```

### 5.6 统计接口
```
GET    /api/v1/stats/dashboard
GET    /api/v1/stats/group/{group_id}
GET    /api/v1/stats/tasks/summary
```

### 5.7 WebSocket接口
```
WS     /ws/task/{task_id}/status  # 任务状态实时推送
WS     /ws/notifications          # 系统通知推送
```

## 6. 部署架构

### 6.1 Docker Compose开发环境
```yaml
version: '3.8'
services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis
      - rabbitmq
      - minio

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"

  postgres:
    image: postgres:14
    environment:
      POSTGRES_DB: qmmm_platform

  redis:
    image: redis:7-alpine

  rabbitmq:
    image: rabbitmq:3-management

  minio:
    image: minio/minio

  celery_worker:
    build: ./backend
    command: celery -A app.workers worker
```

### 6.2 Kubernetes生产环境
- Deployment: backend, frontend, celery-workers
- StatefulSet: postgres, redis, rabbitmq
- Ingress: 路由分发
- PersistentVolume: 数据持久化
- HorizontalPodAutoscaler: 自动扩缩容

## 7. 安全设计

### 7.1 认证授权
- JWT Token认证（Access Token + Refresh Token）
- RBAC角色权限控制
- API接口权限校验

### 7.2 数据安全
- 密码bcrypt加密存储
- 文件上传病毒扫描
- 课题组数据隔离
- 操作日志审计

### 7.3 网络安全
- HTTPS传输加密
- CORS配置
- SQL注入防护
- XSS攻击防护

## 8. 性能优化策略

### 8.1 前端优化
- 代码分割与懒加载
- 3D模型LOD渲染
- 虚拟列表大数据展示
- Web Worker计算密集型任务

### 8.2 后端优化
- 数据库索引优化
- Redis缓存热点数据
- 异步任务处理
- 连接池管理

### 8.3 计算优化
- 计算节点水平扩展
- 任务优先级队列
- 计算结果缓存
- 增量计算支持
