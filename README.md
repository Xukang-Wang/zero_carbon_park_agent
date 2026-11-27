<div align="center">

# 青屿 ZERO · 零碳园区与新型电力系统 AI-Native 多智能体操作系统

**融合 2.5D 七域数字孪生、多智能体对抗博弈与反思自愈、HiGHS 运筹优化、构网型配网、PINN 电池孪生与 910 号文零碳核验的全栈工业智能平台**

[![Python 3.9+](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)](#快速开始)
[![FastAPI + Async SSE](https://img.shields.io/badge/FastAPI-Async%20SSE-009688?logo=fastapi&logoColor=white)](#系统总体架构)
[![Vue 3 + ECharts](https://img.shields.io/badge/Vue%203-ECharts%205-42b883?logo=vuedotjs&logoColor=white)](#界面实景展示与核心功能矩阵)
[![SciPy HiGHS](https://img.shields.io/badge/Solver-HiGHS%20LP--MPC-2e7d32)](#核心算法与物理引擎)
[![Tests](https://img.shields.io/badge/Unit%20Tests-41%20Passing-brightgreen)](#验证与测试)

<br/>

![青屿 ZERO 零碳园区 AI-Native 数字孪生全景](figure/hero-zero-carbon-park.jpg)

</div>

---

## 项目愿景与定位

**青屿 ZERO（`zero_carbon_park_agent`）** 是一个面向工业零碳园区与新型电力系统演进场景的 **AI-Native 多智能体全栈平台**。系统坚持**「推理与控制分离、物理守恒优先、影子运行隔离」**的工业 AI 工程原则：大语言模型与多智能体负责跨模态感知协同、领域知识 RAG 溯源、对抗博弈仲裁与标准 SOP 生成；所有功率平衡、数学规划、潮流/频率物理仿真与安全边界校核均由确定性求解器与物理模型承担。

项目无需 GPU 或云数据库，支持**单机毫秒级稳定运行**，既覆盖当前零碳园区可落地的源网荷储碳水协同运营，也前瞻性集成了电网侧与储能侧的下一代前沿技术实验室。

---

## 界面实景展示与核心功能矩阵

系统侧边栏按三大核心支柱清晰组织，全部页面在本地轻量模式下开箱即用，支持顶栏 **「▶ AI 全景导览」** 六幕自动跨页演示，以及全站 **`Ctrl+K` 青屿 AI 副驾驶** 实时对话诊断。

### 1. 态势感知与 2.5D 七域园区数字孪生 (`/`)

- **AI-Native 神经中枢指挥条**：动态中枢机器人 + 5 位一键诊断专家 Bot（LP-MPC 调度 / 910 碳核查 / AIDC 算电 / BMS 传感 / 物理护栏）。
- **七域 2.5D 交互式数字孪生**：集成光伏、风电、储能、110kV 电网、微网核心、AIDC 智算中心与水务/PEM 绿氢，配备昼夜日月星光、反向粒子能流、4 位悬浮巡航 AI 机器人与 24h 分时电价光谱交互轴。

![园区数字孪生总览实景](figure/ui-digital-twin.png)

### 2. 全景业务舱：全链路桑基流、16 节点血缘图谱、VPP 与工业水务 (`/panorama`)

- **源网荷储算水全链路桑基图**：严格按能量守恒透视每一度绿电去向。
- **16 节点五泳道知识图谱 + BFS 多跳血缘追溯**：点击任意节点实时高亮 1–3 跳上游供能/排污诱因与下游碳排影响，一键唤起 AI 溯源诊断。
- **VPP 虚拟电厂防重算可调容量池 & 工业废水生化监测**：扣除套利占用避免同容量重复算账；双轴追踪 24h `COD / 氨氮 / 硝氮`、滚动 Z-Score 与厌氧产沼发电。

![全景业务与16节点知识图谱实景](figure/ui-panorama-graph.png)

### 3. 新型电力系统与储能前沿实验室 (`/frontier`)

面向高比例新能源接入的下一代电网与储能技术演进，提供四大交互式物理与 AI 沙盘：

- **⚡ 电网侧 · 构网型变流器 (GFM / VSG) & 智能软开关 (SOP)**：基于摇摆方程 $2H\frac{d\Delta f}{dt} = \Delta P - D\Delta f$ 毫秒级积分，支持一键注入极弱电网（`SCR=1.3`）与 40% 负荷冲击；三馈线背靠背 VSC-SOP 拓扑实时治理光伏反送过电压与配网网损。
- **🔋 储能侧 · 五维多时空尺度混合储能 + BMS PINN 热电孪生**：涵盖毫秒飞轮、构网 LFP 锂电、全钒液流 VRFB、PEM 绿氢与 V2G 车网互动集群；支持注入「电芯内部微短路」与「液冷衰减」故障，验证 PINN 物理残差较 45°C 硬件报警提前数小时拦截。
- **📈 电力市场 · 现货负电价捕获 & CfD 对冲**：模拟午间现货负电价（`-0.14 元/kWh`）反向套利与 65% 中长期差价合约对冲。

![构网GFM与智能软开关SOP前沿实验室实景](figure/ui-frontier-gfm-sop.png)

- **⚖️ AI 前沿 · 多智能体对抗博弈议事厅 (Adversarial Debate)**：针对「午间现货负电价 + 过电压」「弱网频率跌落 + 电芯微短路」等高风险冲突，SSE 实时直播**现货交易 Agent**、**零碳算电 Agent** 与**构网安全 Agent（一票物理否决权）**三方博弈，由**首席仲裁 Agent** 输出满足 100% 物理护栏的帕累托共识方案。

![多智能体对抗博弈议事厅实景](figure/ui-frontier-debate.png)

### 4. AI 智能体协同与零碳治理 (`/agents` `/scenarios` `/carbon-analysis` `/missions` `/work-orders`)

- **Agent 机器人中心 (`/agents`)**：7 位专业 Agent 机器人并发 DAG 编排、异步 SSE 推演、**A2A Reflexion 反思自愈闭环**（风险机器人触发调度切换 HiGHS LP-MPC 重算）、**Split Conformal 80% 预测置信带**与**三道确定性物理安全护栏看板**。

![7-Agent机器人协同与A2A Reflexion反思闭环实景](figure/ui-agent-orchestration.png)

| 工作区 | 路由 | 核心能力 |
| :--- | :--- | :--- |
| **LP-MPC 与算电沙盘** | `/scenarios` | HiGHS 线性规划全局最优、不确定性鲁棒优化、碳影子价格 $\lambda$ 扫描**成本–碳排帕累托前沿**，以及 **AIDC 算电协同沙盘**（Checkpoint 时间平移 + GPU DVFS 降频 + 液冷余热回收）。 |
| **零碳 910 与 CFE** | `/carbon-analysis` | 对照**发改环资〔2025〕910 号文**电力等价值（`0.300 kgce/kWh`）核算单位能耗碳排放与当量值陷阱对比；3 项国标引导指标进度环与 **24/7 CFE 小时绿电匹配热力条**。 |
| **AI 协同任务 & AgentOps** | `/missions` `/management` | 7 类白名单工业工具编排、可选外部兼容 LLM 规划简报、人工复核留痕、**AgentOps 五维安全评测雷达**。 |
| **SOP 工单看板 & 数据资产** | `/work-orders` `/data-center` | 四阶段乐观锁闭环工单状态机、**一键 AI 预填标准处置 SOP**、SHA-256 数据指纹与小时明细导出。 |
| **全局青屿 AI 副驾驶** | `Ctrl+K` / 右下角悬浮机器人 | ReAct 路由 + **BM25 工程规范知识卡 RAG (`KB-01`–`KB-08`)** + 5 类确定性工具 + 三道安全护栏 + 页面联动跳转。 |

---

## 系统总体架构与分层设计

系统采用自上而下单向解耦的四层架构：**展示层**（Vue 3 + 按需 ECharts + 2.5D 孪生）→ **网关层**（FastAPI + Uvicorn + Async SSE）→ **业务层**（多智能体编排 + 领域物理模型 + HiGHS 求解引擎）→ **存储层**（SQLite + 知识图谱 + 工程规范知识卡）。

![系统架构](figure/0%20系统架构.png)

<details>
<summary>展开查看原有完整分层架构设计图（领域模型层 / 服务层 / AI Agent 层 / 核心功能版图）</summary>

### 领域模型层
![领域模型层](figure/1%20领域模型层.png)

### 服务层
![服务层](figure/2%20服务层.png)

### AI Agent 层
![AI Agent层](figure/3%20AI%20Agent层.png)

### 核心功能版图
![核心功能](figure/4%20核心功能.png)

</details>

---

## 核心算法与物理引擎

- **HiGHS LP-MPC 与鲁棒优化**（[optimizer.py](backend/services/optimizer.py)）：`<5 ms` 内求解含功率守恒、充放电效率、SOC 边界、期末回归与并网容量上限的全局最优调度，提取对偶影子电价，并支持预留 8% 并网裕度的不确定性鲁棒求解。
- **Split Conformal Prediction 共形预测**（[operations_workflow.py](backend/services/operations_workflow.py)）：基于留出日历史残差计算无分布假设的 80% 置信区间（`P10–P90`）。
- **物理机理与前沿耦合模型**（[domain_extensions.py](backend/services/domain_extensions.py) / [frontier_lab.py](backend/services/frontier_lab.py)）：虚拟同步机摇摆方程积分、背靠背 VSC 软开关潮流转移、一阶 RC + PINN 热残差早筛、AIDC CMOS 功耗缩放（$P_{\text{dyn}} \propto C V^2 f$）与 910 号文电力等价值折标煤核算。

---

## 技术栈

| 层级 | 核心技术 | 说明 |
| :--- | :--- | :--- |
| **前端展示** | Vue 3 + Vite 6 + 按需模块化 ECharts 5 + 自研 2.5D SVG 孪生与动画机器人 | Bento 玻璃拟态设计系统，尊重 `prefers-reduced-motion` |
| **网关通信** | FastAPI + Uvicorn + Pydantic v2 + Async SSE (`text/event-stream`) | 断连检测、心跳保活、超时保护与同源单端口静态托管 |
| **运筹与仿真** | SciPy (HiGHS) + NumPy + 纯 Python 物理机理引擎 | 毫秒级本地求解，零 GPU 依赖 |
| **AI 与知识底座** | 多智能体 DAG / A2A Reflexion / 对抗博弈 / BM25 Hybrid RAG / OpenAI 兼容协议 | 严格工具白名单、三道物理护栏与本地确定性降级 |
| **存储与审计** | SQLite + SHA-256 数据指纹 + 乐观锁版本控制 | 零配置本地持久化，完整保留运行轨迹与人工复核证据 |

---

## 快速开始

### 环境要求

- Python 3.9+
- Node.js 18+

### 方式一：本地单服务模式（推荐，无需 GPU 或 API Key）

```powershell
# 1. 创建并安装后端依赖
python -m venv .venv-local
.\.venv-local\Scripts\python.exe -m pip install -r requirements-local.txt
# 推荐安装 scipy 以启用 HiGHS LP-MPC 线性规划求解器（未安装时自动回退至启发式）
.\.venv-local\Scripts\python.exe -m pip install scipy numpy

# 2. 构建前端生产包
cd frontend
npm ci
npm run build
cd ..

# 3. 启动本地单服务（自动托管前端与 API）
.\start-local.ps1
# 或直接运行：.\.venv-local\Scripts\python.exe run.py local
```

打开浏览器访问 **`http://127.0.0.1:8000`**（API 文档位于 `http://127.0.0.1:8000/docs`）。

### 方式二：完整专业模式 + 前端热更新开发

```bash
pip install -r requirements.txt
python run.py init
python run.py run           # 后端 :8000
cd frontend && npm run dev  # 前端 :5173
```

### 配置可选大模型（OpenAI 兼容接口 / 本机 Ollama）

复制 `.env.example` 为 `.env` 并填入参数（默认走毫秒级本地引擎，按需在界面显式勾选大模型增强；密钥仅后端使用，永不暴露给前端）：

```dotenv
ZERO_CARBON_PARK_AGENT_LLM_API_KEY=your-api-key-here
ZERO_CARBON_PARK_AGENT_LLM_BASE_URL=https://api.deepseek.com/v1
ZERO_CARBON_PARK_AGENT_LLM_MODEL=deepseek-chat
```

---

## 验证与测试

```powershell
# 运行全量单元测试（覆盖物理守恒、LP-MPC 最优性、帕累托、构网 GFM、SOP、PINN、RAG、SSE 与工单状态机）
python -m unittest discover -s tests -v

# 发布前隐私与密钥零泄漏自检
python scripts/check_release_privacy.py
```

---

## 工程边界说明

- 本项目当前使用基于固定随机种子生成的可复现园区仿真数据集（`data/operations.json`）及机理仿真参数，**未接入真实工业现场 PLC / SCADA 设备，不执行任何真实控制指令**。
- 所有调度建议、碳核算核验与 AI 副驾驶结论均运行在只读**影子模式（Shadow Mode）**下，须经人工复核确认。
- 详细架构说明与历史演进记录见 [工作台架构说明](docs/operations-architecture.md) 与 [AI 任务架构文档](docs/ai-missions.md)。
