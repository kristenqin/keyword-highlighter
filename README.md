# Keyword Highlighter

一个基于规则的中文网页关键词高亮 Chrome 浏览器插件，通过词典、统计方法提升阅读效率。

## 项目特点

- 🚀 **插件可独立运行**：无需云端服务即可使用本地词典
- 🎯 **不使用 AI**：基于规则、词典、统计方法，无需 LLM
- 🔧 **可扩展**：支持云端增强，提供智能关键词分析
- 📦 **类型安全**：TypeScript + Python 类型约束

## 项目结构

```
keyword-highlighter/
├── extension/              # Chrome 插件端
│   ├── src/
│   │   ├── content-script/  # 文本提取和高亮渲染
│   │   ├── background/      # 后台服务和 API 通信
│   │   ├── popup/           # 弹出窗口界面
│   │   ├── storage/         # 本地词典管理
│   │   └── shared/          # 类型定义和常量
│   └── public/
│       └── manifest.json
├── server/                 # Python 云端服务
│   ├── app/
│   │   ├── api/            # API 接口
│   │   ├── core/           # 分词、候选生成、评分
│   │   └── dicts/          # 词典文件
│   └── main.py
└── docs/                   # 项目文档
```

## 快速开始

### 插件端开发

```bash
# 安装依赖
cd extension
npm install

# 开发模式
npm run dev

# 构建
npm run build

# 类型检查
npm run type-check
```

构建完成后，在 Chrome 中加载 `extension/dist` 目录作为未打包的扩展程序。

### 云端服务开发

```bash
# 创建虚拟环境（推荐）
cd server
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
uvicorn main:app --reload

# 或者
python main.py
```

服务启动后访问：
- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

## 技术栈

### 插件端
- TypeScript
- Vite
- Chrome Extension Manifest V3
- @crxjs/vite-plugin

### 云端
- Python 3.10+
- FastAPI
- jieba / pkuseg（中文分词）
- Pydantic（数据验证）

## 开发路线

- [x] 阶段一：基础设施搭建
- [ ] 阶段二：插件端 MVP
- [ ] 阶段三：云端服务开发
- [ ] 阶段四：插件与云端集成
- [ ] 阶段五：优化与完善

## 架构文档

详细架构和技术选型请参考：
- [技术栈与结构定义](./docs/技术栈与结构定义.md)
- [落地步骤](./docs/落地步骤.md)

## License

MIT
