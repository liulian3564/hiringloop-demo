HiringLoop V4 — Render 完整部署包

当前状态
已准备完整源码、Dockerfile、Render Blueprint 和公开访问入口。尚未部署到 Render，尚无公网网址。
无需用本包覆盖旧目录；把本目录内容作为独立的新 Git 仓库即可。

上线步骤
1. 注册并登录 GitHub，创建一个私有仓库，例如 hiringloop-demo。
2. 解压本包，上传 HiringLoop_V4_Render 文件夹内的文件到仓库根目录。
   Dockerfile、render.yaml、server.py、index.html 应直接位于根目录，避免多包一层文件夹。
   不要上传原项目的 .env、密钥、.venv、浏览器会话、日志或真实招聘资料。
3. 注册并登录 https://dashboard.render.com/ ，选择 New → Blueprint，连接这个仓库。
4. Render 读取 render.yaml。确认服务方案为 Free（未替你购买付费服务）。填写：
   COSENS_API_KEY：你的 CoSens 密钥。
   COSENS_VIRTUAL_USER_ID：演示专用用户标识，避免调用你的日常工作记忆。该标识必须被你的 CoSens 账户允许使用。
   LLM_API_KEY：你的模型服务密钥。
   LLM_MODEL：模型服务实际支持的模型 ID。
   若使用非默认 OpenAI 地址，在服务的 Environment 中另外加入 LLM_BASE_URL，然后重新部署。
   所有值在 Render 后台输入，不提交 Git，也不需要发到聊天里。
5. 应用 Blueprint，等待构建和部署成功。服务会展示 HTTPS 地址（以 Render 实际返回地址为准）。
6. 打开部署成功后的 HTTPS 地址即可进入，无需账号或访问密码。把这个网址发给面试官即可。
   API 密钥仍仅配置在 Render 后台，不发给访客。

如果不用 Blueprint，手动新建 Web Service：
- 连接同一仓库，选择 Docker。
- 方案选 Free；Health Check Path 填 /healthz。
- 手动添加上述环境变量。
- Dockerfile 自带启动命令，不要设置 Static Site，也不要用 python app.py 代替部署入口。

上线验收
1. 在无痕窗口打开网址，应直接显示页面，不出现登录提示。
2. 确认顶部“真实 CoSens SDK”，开始搜索。
3. 检查真实搜索结果及召回记录。没有凭据、模型/网络错误时应显示失败，不应出现伪造成功。
4. 填入反馈 → 分析 → 人工确认要求 → 生成修订方案 → 人工认可学习。
5. 等待真实 Recipe 发布；需要澄清时人工回答。
6. 点击“应用经验开启下一轮”，确认回到顶部、轮次增加、历史证据可展开、反馈清空。
7. 核对新搜索的 Recipe 版本，并验证下一轮学习引用该版本。
云端首次演示的 Memory 可能为空；本包不自动导入或伪造记忆。确认的新业务要求会按现有流程写入 CoSens。

面试分享注意
- 免费实例空闲15分钟后休眠，下一次打开通常需要约1分钟唤醒。面试前先打开网址。
- Render 免费托管不代表 CoSens/模型 API 免费；真实调用仍使用你的账户额度。
- 这是单岗位、共享演示身份。任何能访问网址的人都能触发真实调用及写入演示 Memory；不包含多租户账户隔离。
- 只使用虚构演示资料。多个面试官需要相互隔离时，应分别部署并配置不同演示用户标识。
- 轮次历史仍在面试官当前标签页 sessionStorage；不是跨浏览器长期保存。你本地旧历史不会随源码上线。
- 演示结束后可暂停服务。

实现与验证
- 保留 V4 单页三个模块和真实 Python CoSens SDK 调用。
- 新增 server.py WSGI 部署入口、Gunicorn、多线程服务、健康检查、公开访问（无需登录）。
- 只开放当前单岗位界面使用的 API；未知接口、跨站请求及异常请求大小会被拒绝。
- 访问密码与 API 密钥均为服务端环境变量，错误信息做密钥替换。
- 测试通过：22项 Python（含10项部署入口测试）+ 7项前端状态测试。
- 未在此环境构建 Docker 镜像（未安装 Docker），未执行 Render 云端构建或真实 CoSens 端到端验收。
- 包内测试所用密码为显式 test-only 数据，不能用于生产访问。

重跑测试
python -m unittest -v test_engine test_v4 test_server
node test_v4_frontend.cjs

官方参考（核对日期：2026-12-03）
https://render.com/docs/web-services
https://render.com/docs/blueprint-spec
https://render.com/docs/configure-environment-variables
https://render.com/docs/free
