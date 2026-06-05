# QM/MM混合模拟与酶催化反应机理解析平台

量子力学/分子力学（QM/MM）混合模拟平台，用于酶催化反应机理研究。

## 功能特性

### 核心模拟功能
- **PDB文件上传与预处理**：支持酶-底物复合物PDB文件上传，自动验证格式
- **活性位点自动识别**：基于配体距离和催化残基预测活性位点
- **QM/MM区域智能划分**：自动划分量子力学和分子力学区域
- **任务状态自动流转**：
  - 待提交 → 活性区划分 → 参数校验 → QM/MM计算中 → 反应坐标扫描 → 完成/异常

### 智能计算引擎
- **实时监控**：QM区域能量梯度、边界误差、SCF收敛状态
- **自适应调整**：当反应势垒超过阈值时，自动升级基组或扩大QM区域
- **调整日志**：完整记录所有参数调整历史和原因

### 结果分析与可视化
- **自由能曲线**：自动生成反应路径自由能变化图
- **过渡态结构**：分析关键键长、键角和电荷分布
- **反应路径动画**：生成反应过程结构变化动画数据
- **智能突变推荐**：基于能量分解分析，推荐可降低活化能的点突变位点

### 审批与发布系统
- **两级审批**：
  1. 计算化学家审核结构合理性
  2. 实验生物学家验证生物相关性
- **公开数据库**：审批通过后自动发布至公开数据库

### 异常监控
- **课题组监控**：连续3次QM/MM边界误差超限，自动暂停该课题组新任务
- **实时通知**：异常情况自动通知课题组组长

### 数据导出与统计
- **多维度导出**：按酶类别、反应类型、日期范围导出原始轨迹和能量数据
- **性能看板**：每日统计模拟完成率、平均势垒、计算耗时
- **实时仪表盘**：可视化展示系统运行状态

## 技术架构

### 后端
- **框架**：FastAPI
- **数据库**：SQLite（开发）/ PostgreSQL（生产）
- **ORM**：SQLAlchemy
- **缓存**：Redis
- **消息队列**：RabbitMQ / Celery
- **实时通信**：WebSocket

### 前端
- **框架**：React 18 + TypeScript
- **构建工具**：Vite
- **样式**：Tailwind CSS
- **图表**：Recharts
- **状态管理**：Zustand
- **路由**：React Router

## 项目结构

```
210039/
├── backend/                    # 后端FastAPI应用
│   ├── app/
│   │   ├── api/                # API路由
│   │   │   ├── deps.py         # 依赖注入
│   │   │   └── v1/
│   │   │       ├── auth.py     # 认证接口
│   │   │       ├── tasks.py    # 任务接口
│   │   │       ├── files.py    # 文件接口
│   │   │       ├── approval.py # 审批接口
│   │   │       └── stats.py    # 统计接口
│   │   ├── core/               # 核心模块
│   │   │   ├── security.py     # JWT认证、密码哈希
│   │   │   ├── websocket.py    # WebSocket管理
│   │   │   └── exceptions.py   # 异常定义
│   │   ├── db/                 # 数据库
│   │   │   ├── base.py         # 基类模型
│   │   │   └── session.py      # 会话管理
│   │   ├── engine/             # 计算引擎
│   │   │   ├── active_site_detection.py   # 活性位点检测
│   │   │   ├── adaptive_engine.py         # 自适应计算引擎
│   │   │   ├── energy_analysis.py         # 能量分析
│   │   │   └── visualization.py           # 可视化引擎
│   │   ├── models/             # 数据模型
│   │   │   ├── user.py
│   │   │   ├── task.py
│   │   │   ├── file.py
│   │   │   └── approval.py
│   │   ├── schemas/            # Pydantic模型
│   │   ├── services/           # 业务逻辑层
│   │   │   ├── task_service.py
│   │   │   ├── user_service.py
│   │   │   ├── approval_service.py
│   │   │   └── stats_service.py
│   │   ├── utils/              # 工具函数
│   │   │   └── pdb_parser.py   # PDB文件解析
│   │   ├── config.py           # 配置管理
│   │   └── main.py             # 主入口
│   ├── requirements.txt
│   └── test_api.py
├── frontend/                   # 前端React应用
│   ├── src/
│   │   ├── components/         # 公共组件
│   │   │   ├── Layout.tsx
│   │   │   └── StatusBadge.tsx
│   │   ├── pages/              # 页面
│   │   │   ├── Login.tsx
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Tasks.tsx
│   │   │   └── TaskDetail.tsx
│   │   ├── services/           # API服务
│   │   │   └── api.ts
│   │   ├── store/              # 状态管理
│   │   │   └── index.ts
│   │   ├── types/              # 类型定义
│   │   │   └── index.ts
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── index.css
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── tailwind.config.js
└── .trae/
    └── documents/
        ├── PRD.md              # 产品需求文档
        └── technical-architecture.md  # 技术架构文档
```

## 快速开始

### 环境要求
- Python 3.10+
- Node.js 18+
- npm 或 yarn

### 启动后端服务

```bash
cd backend

# 创建虚拟环境
python -m venv venv

# Windows激活
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端服务将在 http://localhost:8000 启动

API文档地址：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 启动前端服务

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务
npm run dev
```

前端服务将在 http://localhost:3000 启动

### 演示账号
```
用户名: demo
密码: demo123
```

## API测试

运行自动化API测试：

```bash
cd backend
python test_api.py
```

## 核心算法模块

### 1. 活性位点检测
- **配体距离法**：识别配体周围6Å范围内的残基
- **催化三联体识别**：自动检测Ser-His-Asp等经典催化模式
- **保守残基分析**：基于Pfam数据库的保守性分析

### 2. QM/MM划分
- **分层划分**：活性中心（配体+催化残基）→ 第一壳层（3Å）→ 第二壳层（6Å）
- **边界处理**：采用连接原子方法处理QM/MM边界
- **基组级别**：支持STO-3G → def2-TZVP六级基组自动升级

### 3. 自适应计算引擎
- **误差监控**：实时监控能量梯度（<0.0003 Hartree/Bohr）和边界误差（<0.5 kcal/mol）
- **势垒阈值**：默认30 kcal/mol，超过自动调整参数
- **调整策略**：优先升级基组，其次扩大QM区域

### 4. 突变推荐引擎
- **能量分解**：基于FMO方法的残基能量贡献分析
- **突变预测**：考虑静电、空间、氢键等多因素
- **置信度评分**：基于历史数据的机器学习评分模型

## 配置说明

主要配置参数在 [backend/app/config.py](file:///d:/新项目/210039/backend/app/config.py)：

```python
BOUNDARY_ERROR_THRESHOLD = 0.5        # 边界误差阈值 (kcal/mol)
ENERGY_GRADIENT_THRESHOLD = 0.0003    # 能量梯度阈值 (Hartree/Bohr)
REACTION_BARRIER_THRESHOLD = 30.0     # 反应势垒阈值 (kcal/mol)
CONSECUTIVE_ERROR_THRESHOLD = 3       # 连续误差次数阈值
```

## 开发计划

### 已完成
- ✅ 后端API框架与数据库设计
- ✅ 用户认证与权限系统
- ✅ 任务状态管理与工作流引擎
- ✅ QM/MM计算模拟引擎
- ✅ 活性位点检测与QM区域划分
- ✅ 自适应计算调整机制
- ✅ 能量分析与突变推荐
- ✅ 审批工作流系统
- ✅ 性能统计看板
- ✅ 前端核心页面（登录、仪表盘、任务列表、任务详情）
- ✅ 自由能曲线可视化
- ✅ WebSocket实时推送

### 计划中
- ⏳ 反应路径动画播放器
- ⏳ 3D分子结构可视化（使用NGL Viewer）
- ⏳ 高级数据筛选与导出
- ⏳ 课题组管理界面
- ⏳ 通知中心
- ⏳ 系统设置页面
- ⏳ 完整的审批流程界面
- ⏳ 公开数据库浏览页面
- ⏳ 移动端适配

## 许可证

MIT License

## 联系方式

如有问题或建议，请提交Issue。
