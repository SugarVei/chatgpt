# Paper-Reader-Pro 目录结构规划

```text
paper-reader-pro/
├─ frontend/                              # Vue 3 + Tailwind 前端工程
│  ├─ public/
│  ├─ src/
│  │  ├─ app/
│  │  │  ├─ router/                       # 路由与页面级布局（阅读模式/分析模式）
│  │  │  ├─ stores/                       # Pinia 状态管理（文献库、配置、会话）
│  │  │  └─ providers/                    # API 客户端封装
│  │  ├─ components/
│  │  │  ├─ layout/                       # 侧边栏、顶部 Tab、主工作区容器
│  │  │  ├─ library/                      # 文献库列表、拖拽上传
│  │  │  ├─ reader/                       # 双栏阅读视图、滚动同步、坐标映射渲染
│  │  │  ├─ analysis/                     # Claude 风格聊天窗口
│  │  │  └─ common/                       # 按钮、卡片、输入框等通用组件
│  │  ├─ pages/
│  │  │  ├─ ReaderPage.vue
│  │  │  └─ AnalysisPage.vue
│  │  ├─ styles/
│  │  │  └─ tailwind.css
│  │  └─ main.ts
│  ├─ index.html
│  ├─ package.json
│  └─ tailwind.config.js
│
├─ backend/                               # FastAPI 后端
│  ├─ app/
│  │  ├─ api/
│  │  │  ├─ v1/
│  │  │  │  ├─ routes_pdf.py              # 上传、解析、页面结构返回
│  │  │  │  ├─ routes_translate.py        # OpenAI 翻译接口
│  │  │  │  └─ routes_analysis.py         # Gemini 分析接口
│  │  │  └─ deps.py
│  │  ├─ core/
│  │  │  ├─ config.py                     # 环境变量与密钥管理
│  │  │  └─ logging.py
│  │  ├─ schemas/
│  │  │  ├─ pdf_schema.py                 # 坐标化段落结构
│  │  │  ├─ translate_schema.py
│  │  │  └─ analysis_schema.py
│  │  ├─ services/
│  │  │  ├─ pdf_parser.py                 # PyMuPDF 坐标解析（本次核心）
│  │  │  ├─ translator_openai.py
│  │  │  └─ analyst_gemini.py
│  │  ├─ utils/
│  │  │  ├─ text_filters.py               # 公式/伪代码过滤规则
│  │  │  └─ geometry.py                   # 坐标工具函数
│  │  └─ main.py
│  ├─ tests/
│  │  ├─ test_pdf_parser.py
│  │  └─ fixtures/
│  ├─ requirements.txt
│  └─ pyproject.toml
│
├─ data/
│  ├─ uploads/                            # 上传 PDF 临时目录
│  ├─ parsed/                             # 解析后的结构化 JSON
│  └─ cache/
│
├─ scripts/
│  ├─ dev.sh                              # 一键启动前后端开发环境
│  └─ worker.sh                           # 后台任务（可选）
│
├─ .env.example
├─ docker-compose.yml
└─ README.md
```

> 当前阶段优先落地后端 `pdf_parser.py`，先把「英文段落 + Bounding Box + 过滤复杂元素」的数据结构打稳，再对接翻译与前端绝对定位渲染。
