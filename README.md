<div align="center">

# 青屿 ZERO · 零碳园区与新型电力系统多智能体综合管理平台

**统筹能源侧（源网荷储）、碳管理侧（910/650/CBAM）、资产市场侧（预测·诊断·金融）与服务运营侧（多 Agent 闭环）的全栈工业智能平台**

[![Python 3.9+](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)](#快速开始)
[![FastAPI + Async SSE](https://img.shields.io/badge/FastAPI-Async%20SSE-009688?logo=fastapi&logoColor=white)](#系统总体架构)
[![Vue 3 + ECharts](https://img.shields.io/badge/Vue%203-ECharts%205-42b883?logo=vuedotjs&logoColor=white)](#四大业务域与界面实景展示)
[![SciPy HiGHS MILP](https://img.shields.io/badge/Solver-HiGHS%20LP%20%2F%20MILP%20%2F%20CVaR-2e7d32)](#核心算法与物理引擎)
[![Tests](https://img.shields.io/badge/Unit%20Tests-48%20Passing-brightgreen)](#验证与测试)

<br/>

![青屿 ZERO 零碳园区数字孪生全景](figure/hero-zero-carbon-park.jpg)

</div>

---

## 项目定位与核心价值

**青屿 ZERO（`zero_carbon_park_agent`）** 是一套面向工业零碳园区全生命周期运营与新型电力系统演进的全栈综合管理平台。平台围绕工业现场 **「推理与控制分离、物理守恒优先、影子运行隔离、跨模块闭环留痕」** 四项工程原则构建：

- **统一物理数据底座**：基于 SQLite WAL 构建 **90 天（2,160 小时）物理气象耦合数据库**（`data/qingyu_park.db`），完整刻画太阳辐照度 GHI/温度修正光伏出力、风速三次方风机功率曲线、制造/智算/暖通/水务分区负荷、日前/实时双轨现货 LMP（内生午间负电价）与时变电网排放因子，内置 5 类典型极端工况日一键切换。
- **纯 CPU 前沿算法套件**：零 GPU 依赖，依托 `SciPy 1.13 (HiGHS linprog/milp)`、`scikit-learn` 与 `NetworkX`，在单机毫秒至百毫秒级内实现 **GBR-CQR 概率时序预测**、**0/1 离散启停 MILP**、**两阶段随机 CVaR 风险前沿**、**6 母线 DC-OPF 直流潮流与节点 LMP**、**1 阶 RC-EKF 电芯估计**及 **FFT 希尔伯特包络谱故障诊断**。
- **Agent 深度业务闭环**：全站融合 7 位协同 Agent 机器人、三方对抗博弈仲裁、9 工具 ReAct 副驾驶（20 张权威工程规范知识卡 Hybrid RAG）及 **「异常捕获 → AI 研判 → 沙盘零越限核验 → HITL 审批影子生效」** 全局闭环追踪条。

---

## 四大业务域与界面实景展示

前端侧边栏按零碳园区四大核心业务域精简为 **8 个单行清晰入口**（同类能力通过页内子标签页无损聚合），首页将 **2.5D 源网荷储动态数字孪生大屏首屏置顶**，同时支持顶栏 **「▶ AI 全景导览」** 八幕自动跨页演示，以及全站 **`Ctrl+K` 青屿 AI 副驾驶** 实时对话诊断。

### 一、能源侧 · 源网荷储与新型电力系统

#### 1. 园区数字孪生 (`/`)
- **2.5D 七域源网荷储数字孪生（首屏置顶）**：打开主页即直击 5MWp 光伏方阵与逆变器、3MW 永磁直驱风电与箱变、液冷储能集装箱与 PCS、110kV 双回铁塔主变与 SOP、精密制造与 10kV 发光环网母线中枢、1.2MW 液冷 AIDC 智算与 CDU 余热机组、生态水务沉淀池与 PEM 储氢罐；10 条多物理场管网实时呈现绿电、储能、主网、液冷余热与氢水循环流动，配备 4 位悬浮巡航 AI 机器人与 24h 分时电价光谱轴。
- **典型工况快选与四大业务域导览**：支持一键切换「晴朗高光」「午间负电价」「高温热浪」「强风大发」「梅雨弱光」5 类物理工况日，其下承接核心 KPI 卡片、四大业务域导览卡与多智能体神经中枢。

![园区源网荷储2.5D动态数字孪生模块](figure/ui-digital-twin.png)

#### 2. 全景能流、16 节点血缘图谱与 6 母线 DC-OPF (`/panorama`)
- **源网荷储算水全链路桑基图 + 16 节点五泳道知识图谱**：按能量守恒透视每度绿电去向，点击任意节点执行 1–3 跳 BFS 上下游因果溯源。
- **交互式 6 母线 8 支路 DC-OPF 直流最优潮流**：自由拖动负荷倍率与支路热稳定限额，实时诱发馈线阻塞并观察由对偶乘子直接导出的各母线 **节点边际电价（LMP）分化**。
- **VPP 防重算容量池 & 工业废水生化监测**：双轴追踪 24h `COD / 氨氮 / 硝氮`、Z-Score 预警与厌氧沼气发电回馈。

![全景能流与6母线DC-OPF直流潮流拓扑实景](figure/ui-panorama-dcopf.png)

#### 3. 构网型配网、混合储能 PINN 与三方博弈前沿 (`/frontier`)
- **构网型变流器 (GFM/VSG) & 智能软开关 (SOP)**：基于摇摆方程 $2H\frac{d\Delta f}{dt} = \Delta P - D\Delta f$ 积分模拟弱电网（`SCR=1.3`）惯量穿越；三馈线背靠背 VSC-SOP 实时治理光伏反送过电压。
- **五维混合储能矩阵 + BMS PINN 热电孪生**：飞轮、LFP 锂电、全钒液流 VRFB、PEM 绿氢与 V2G 车网互动协同；支持注入「微短路」「液冷失效」验证 PINN 热残差提前拦截。
- **多智能体对抗博弈议事厅 (Adversarial Debate)**：SSE 实时直播现货交易、零碳算电与构网安全三方激辩，首席仲裁 Agent 输出帕累托共识并支持**一键派发闭环工单**。

![构网GFM与智能软开关SOP实景](figure/ui-frontier-gfm-sop.png)

![多智能体对抗博弈议事厅实景](figure/ui-frontier-debate.png)

---

### 二、碳管理侧 · 绿电直连与零碳合规

#### 4. 绿电直连（650/1192 号文）、欧盟 CBAM 与 910 号文核验 (`/direct-green`)
- **650 号文三大政策红线仪表盘**：动态校验新能源自发自用占比（`≥60%`）、反送公共电网占比（`≤20%`）与总用电物理绿电占比（`≥35%`），触发红线时可一键发起防逆流 MILP 闭环工单。
- **1192 号文电费账本与储能混充稀释追踪**：实时滑块对比压减接网容量前后的年度电费节省；逐小时按电量加权追踪电池物理绿电纯度，杜绝谷电混充洗绿。
- **欧盟 CBAM 出口碳关税账本 & 发改环资〔2025〕910 号文核验**：逐工序核算铝锭、特钢、功率模组 CBAM 关税节省；对照电力等价值（`0.300 kgce/kWh`）与当量值（`0.1229`）误算陷阱，配合 24/7 CFE 小时匹配柱图。

![绿电直连650/1192三大政策红线模块](figure/ui-direct-green-redlines.png)

![1192号文电费账本与储能混充绿电纯度追踪模块](figure/ui-direct-green-cbam.png)

#### 5. 高阶运筹（LP / MILP / CVaR）与 AIDC 算电协同沙盘 (`/scenarios`)
- **HiGHS LP-MPC & 帕累托前沿**：扫描碳影子价格 $\lambda$ 刻画成本–碳排放全局帕累托最优边界。
- **0/1 离散启停 MILP & 两阶段随机 CVaR**：引入储能严格充放互斥、PEM 电解槽 ≥20% 最小负荷与启停费用及防逆流硬约束；基于 5 类气象情景树求解期望成本与 90% 尾部 CVaR 有效前沿。
- **AIDC 算电协同交互沙盘**：量化评估离线训练 Checkpoint 时间平移、峰段 GPU DVFS 降频（$P_{\text{dyn}} \propto C V^2 f$）与液冷余热替代燃气的综合降本减碳效益。

---

### 三、资产与市场侧 · 预测诊断与工程金融

#### 6. 预测诊断与数据 (`/forecast-lab` · 页内切换 `/data-center`)
- **GBR-CQR 概率时序预测与三模型回测**：严格时间因果三段分割（训练/共形校准/留出测试），对比 `Baseline`、`Ridge-Fourier` 与 `GBR-CQR`（P10/P50/P90 风扇图 + 单调重排），输出 `MAPE`、`RMSE`、`CRPS`、`Pinball Loss`、`Winkler Score` 与特征重要性。
- **1 阶 RC-EKF 电芯估计 & FFT 轴承包络谱诊断**：实时演示 EKF 消除初始 SOC 偏差并捕捉微短路电压新息残差；采用零相移带通滤波 + 希尔伯特包络解调检出旋转设备轴承外圈故障特征频率（BPFO），叠加 `IsolationForest` 与双阈值滞回告警状态机，支持一键发起预测性维护闭环工单。
- **90 天物理数据底座与资产台账（页内子标签切换）**：透视 SQLite WAL 数据库统计、SHA-256 数据指纹、质量门禁、7 类园区资产台账与小时明细导出，支持按自定义种子在线重建数据库。

![GBR-CQR概率预测风扇图与多模型回测模块](figure/ui-forecast-diagnostics.png)

#### 7. 现货与工程金融 (`/market-finance`)
- **电力现货 30 天量化回测与 CfD 对冲**：基于数据库真实 DA/RT LMP 曲线测算负电价捕获、实时偏差考核与 CfD 波动率降幅（95% VaR/CVaR），并严格切分储能套利与 VPP 备用容量杜绝重复算账。
- **SPV 工程金融与可融资性（Bankability）沙盘**：调节债务杠杆、贷款利率、PPA 锁价比例与电价，实时输出税后 **WACC**、**首年现金流瀑布图**、**15 年 CFADS 与 P50/P90 DSCR 银行红线**、**LCOE/LCOS**、**绿色 REITs 退出估值**与 **5×5 PPA×CAPEX 资本金 IRR 敏感性热力矩阵**。

![SPV能源工程金融：现金流瀑布、15年DSCR与IRR敏感性热力矩阵模块](figure/ui-market-finance.png)

---

### 四、服务与运营侧 · AI 智能体闭环治理

#### 8. AI 协同与闭环 (`/closed-loop` · 页内切换 `/agents` `/missions`)
- **闭环工单与 AgentOps 六维评测**：跨模块异常/共识/策略一键建单并自动附带参数快照与 4 步工程 SOP；经 `异常捕获 → AI 研判 → 沙盘零越限核验 → HITL 审批` 后激活**数字孪生影子策略叠加层**（支持一键回退基线），全程写入不可篡改审计链；六维 AgentOps 雷达实时观测物理守恒、护栏零越限、证据引用率与响应延迟。
- **7-Agent 并发 DAG 与 A2A Reflexion 自愈（页内子标签切换）**：异步 SSE 流式推送各节点执行轨迹与耗时，风险复核 Agent 发现启发式缺口时自动触发调度 Agent 切换 HiGHS LP-MPC 反思重算；同步集成 **AI 协同任务中心** 与全站 `Ctrl+K` **9 工具 ReAct 副驾驶（20 张领域知识卡 `KB-01`–`KB-20`）**。

![AgentOps六维评测雷达与影子策略生效总控模块](figure/ui-closed-loop-agentops.png)

![7-Agent机器人协同与三道物理护栏模块](figure/ui-agent-orchestration.png)

---

## 系统总体架构

系统采用自上而下单向解耦的四层全栈架构：**展示层**（Vue 3 + 按需 ECharts 5 + 2.5D SVG 物理孪生）→ **网关层**（FastAPI + Uvicorn + Async SSE）→ **业务与算法层**（多智能体编排 + HiGHS LP/MILP/CVaR/DC-OPF + GBR-CQR + EKF/FFT + 金融/直连引擎）→ **统一数据底座**（SQLite WAL 90 天物理库 + 20 张工程知识卡 + 审计闭环）。

![系统架构](figure/0%20系统架构.png)

<details>
<summary>展开查看分层详细架构图（领域模型层 / 服务层 / AI Agent 层 / 核心功能版图）</summary>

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

| 模块 | 文件位置 | 核心方法与工程约束 |
| :--- | :--- | :--- |
| **统一物理数据生成器** | [build_park_database.py](scripts/build_park_database.py) / [park_db.py](backend/services/park_db.py) | 90 天 AR(1) 气象云量、单二极管温度修正光伏、分段三次方风机曲线、分区负荷、内生负电价 DA/RT LMP、SQLite WAL |
| **概率时序预测** | [forecasting_engine.py](backend/services/forecasting_engine.py) | 严格时间因果三段分割、`GradientBoostingRegressor(quantile)` + 单调重排 + CQR 校准、CRPS/Pinball/Winkler 回测 |
| **高阶运筹优化** | [optimizer.py](backend/services/optimizer.py) | HiGHS `linprog` (LP-MPC / Robust / 两阶段 CVaR / 6 母线 DC-OPF LMP) + `scipy.optimize.milp` (0/1 储能互斥与电解槽启停) |
| **工业信号诊断** | [signal_diagnostics.py](backend/services/signal_diagnostics.py) | 1 阶 RC-EKF 卡尔曼滤波、`sosfiltfilt` + 希尔伯特包络谱 BPFO 检测、`IsolationForest` + 双阈值滞回告警状态机 |
| **直连·金融·现货** | [direct_green.py](backend/services/direct_green.py) / [project_finance.py](backend/services/project_finance.py) / [spot_market.py](backend/services/spot_market.py) | 650/1192 三大红线、储能混充稀释、CBAM 碳税、SPV WACC/DSCR/IRR 瀑布热力、30 天现货 CfD 回测 |
| **构网前沿与闭环治理** | [frontier_lab.py](backend/services/frontier_lab.py) / [closed_loop.py](backend/services/closed_loop.py) / [copilot.py](backend/services/copilot.py) | 构网 VSG 摇摆方程、SOP 电压治理、PINN 热残差、三方对抗博弈、4 阶段闭环影子叠加层、20 卡 RAG + 9 工具 ReAct |

---

## 快速开始与使用指南

### 环境要求

- Python 3.9+（本地 CPU 即可，无需 GPU）
- Node.js 18+

### 方式一：本地单服务模式（推荐，开箱即用）

```powershell
# 1. 创建虚拟环境并安装核心依赖
python -m venv .venv-local
.\.venv-local\Scripts\python.exe -m pip install -r requirements-local.txt
.\.venv-local\Scripts\python.exe -m pip install scipy numpy scikit-learn networkx pandas

# 2. 生成 90 天物理气象耦合数据库与同步数据文件（首次运行或需重置时执行）
.\.venv-local\Scripts\python.exe scripts/build_park_database.py

# 3. 构建前端生产包
cd frontend
npm ci
npm run build
cd ..

# 4. 启动本地单服务（同时托管前端页面与全部后端 API）
.\start-local.ps1
# 或直接运行：.\.venv-local\Scripts\python.exe -m uvicorn backend.local_app:app --host 127.0.0.1 --port 8000
```

打开浏览器访问 **`http://127.0.0.1:8000`**（交互式 API 文档位于 `http://127.0.0.1:8000/docs`）。

### 方式二：前后端分离开发模式（热更新）

```bash
# 终端 1：启动后端 API
python -m uvicorn backend.local_app:app --host 127.0.0.1 --port 8000 --reload

# 终端 2：启动前端 Vite 开发服务器
cd frontend && npm run dev
```

### 可选：配置外部大语言模型（OpenAI 兼容接口 / 本机 Ollama）

默认纯本地确定性引擎即可实现全功能毫秒级运行；如需启用大模型增强对话、任务规划与博弈仲裁，复制 `.env.example` 为 `.env` 并填入配置（密钥仅后端读取，永不暴露给前端）：

```dotenv
ZERO_CARBON_PARK_AGENT_LLM_API_KEY=your-api-key-here
ZERO_CARBON_PARK_AGENT_LLM_BASE_URL=https://api.deepseek.com/v1
ZERO_CARBON_PARK_AGENT_LLM_MODEL=deepseek-chat
```

### 典型体验流程

1. **工况切换与孪生联动**：在首页顶部的典型工况快选条点击「梅雨弱光」「负电价冲击」或「高温热浪」，观察 2.5D 数字孪生设备出力、管网流向与能碳指标实时变化；点击任意设备区块查看物理详情。
2. **故障诊断 → 闭环生效**：进入「概率预测与设备诊断」，在 EKF 或 FFT 面板注入故障并点击 **「→ 发起闭环处置工单」**，通过底部悬浮闭环追踪条依次推进至 **「HITL 审批并影子生效 ⚡」**，返回首页即可查看影子策略生效状态与审计记录。
3. **AI 副驾驶与全景导览**：按 `Ctrl+K` 唤起青屿 AI 副驾驶提问（如“评估今日绿电直连 650 红线与项目金融 DSCR”），或点击顶栏 **「▶ AI 全景导览」** 开启 8 幕跨页自动讲解。

---

## 验证与测试

```powershell
# 运行全量 48 项单元测试（涵盖 90 天物理库、CQR 预测、LP/MILP/CVaR/DC-OPF、EKF/FFT、直连/金融/现货、构网/博弈、RAG/Copilot 与闭环状态机）
python -m unittest discover -s tests -v

# 发布前隐私与密钥零泄漏自检
python scripts/check_release_privacy.py
```

---

## 工程边界说明

- 本项目内置基于固定随机种子（`seed=42`）生成的 90 天物理耦合仿真数据集（`data/qingyu_park.db` & `data/operations.json`），**未接入真实工业现场 PLC / SCADA 设备，不向现场设备下发控制指令**。
- 所有运筹策略、碳核算核验与 AI 闭环处置均运行在只读**影子模式（Shadow Mode）**下，须经人工（HITL）独立复核确认。
- 更多设计文档见 [工作台架构说明](docs/operations-architecture.md) 与 [AI 任务架构文档](docs/ai-missions.md)。
