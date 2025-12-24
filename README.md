# 酒店评论分析Web系统

## 项目概述

本项目是酒店评论爬取及情感分析可视化系统的Web版本，采用前后端分离架构，提供更友好的Web界面和API服务。

## 技术栈

### 后端
- Python 3.11+
- FastAPI
- Pydantic
- Uvicorn

### 前端
- UmiJS 3.x
- React 17
- TypeScript
- Ant Design
- ECharts

## 项目结构

```
.
├── backend/               # FastAPI后端
│   ├── core/             # 核心配置
│   ├── data/             # 数据处理
│   ├── models/           # 数据模型
│   ├── routers/          # API路由
│   ├── utils/            # 工具函数
│   ├── __init__.py
│   └── main.py           # 后端入口
├── docker-compose.yml     # Docker部署配置
├── environment.yml        # Conda环境配置
├── frontend/              # UmiJS前端
│   ├── src/              # 前端源代码
│   ├── .umirc.ts         # Umi配置
│   ├── package.json      # 前端依赖
│   └── tsconfig.json     # TypeScript配置
└── package-lock.json      # 根目录依赖
```

## 快速开始

### 方式一：Docker部署

```bash
docker-compose up -d
```

### 方式二：本地运行

#### 后端启动

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端启动

```bash
cd frontend
npm install
npm run dev
```

### 方式三：Conda环境

```bash
conda env create -f environment.yml
conda activate hotel-analyzer
```

## API文档

启动后端后，访问以下地址查看API文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 功能特性

### 后端API

- 酒店数据管理
- 评论数据接口
- 情感分析服务
- 可视化数据接口

### 前端界面

- 数据可视化仪表盘
- 酒店列表展示
- 评论详情页
- 情感趋势图
- 词云展示
- 多维度筛选

## 配置说明

### 环境变量

```bash
# 数据库配置
DATABASE_URL=sqlite:///./hotel.db

# 端口配置
PORT=8000

# 跨域配置
CORS_ORIGINS=http://localhost:8000,http://localhost:3000
```

### Umi配置

前端配置文件：`frontend/.umirc.ts`

```typescript
export default {
  routes: [
    { path: '/', component: '@/pages/index' },
    { path: '/dashboard', component: '@/pages/dashboard' },
    { path: '/hotels', component: '@/pages/hotels' },
    { path: '/comments', component: '@/pages/comments' },
  ],
  proxy: {
    '/api': {
      target: 'http://localhost:8000/',
      changeOrigin: true,
    },
  },
};
```

## 开发指南

### 代码规范

- 后端：遵循PEP8规范
- 前端：使用ESLint+Prettier

### 提交规范

```
feat: 新增功能
fix: 修复bug
docs: 文档更新
style: 代码格式
refactor: 代码重构
perf: 性能优化
test: 测试相关
chore: 构建/工具
```

## 部署说明

### 生产环境

```bash
# 后端
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4

# 前端
npm run build
# 部署dist目录到静态服务器
```

### Docker部署

```bash
docker build -t hotel-analyzer-backend ./backend
docker build -t hotel-analyzer-frontend ./frontend
docker-compose up -d
```