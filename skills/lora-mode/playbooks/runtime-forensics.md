# runtime-forensics: 活进程运行时取证

适用：问题只在运行中的进程出现，需要 CPU、内存、事件循环、调用栈或网络证据。默认先取证，不直接改代码修复；用户已要求修复时按 `playbooks/bug-fix.md` 进入修复。

## 步骤

1. **确认目标。** 核对进程、版本、环境、启动时间和实例，避免采样到旧进程或其他工作区。
2. **选择最小证据。** CPU 用 profile 或栈采样，内存用 heap snapshot 与分配趋势，交互问题用浏览器 CDP trace，阻塞问题用事件循环与调用栈。先选能区分假设的证据。
3. **采集。** 记录触发操作、采样区间和工具参数。输出放到本任务的新 scratch 目录，不覆盖已有材料。
4. **缩小到机制。** 找出热点、retainer、阻塞调用或异常事件链，把 artifact 缩减为主代理能检查的事实。
5. **验证机制。** 加临时 instrumentation、受控输入或最小实验证明该机制能产生观察到的症状。相关性能判断遵守 `references/engineering-principles.md`。
6. **映射源码。** 将栈帧、对象或事件定位到文件、符号和行号。符号缺失时说明限制，不猜映射。
7. **交付或移交。** 给出原始 artifact 路径、采样条件、机制、源码位置、置信依据和未验证范围。修复时附原始复现与修复后同条件证据。

涉及敏感 payload 时只在本地分析，不上传或发布原始 trace。

## 证据形态

进程标识、profile/trace/heap、采集命令、instrumentation 输出、源码位置。

来源：改写自 pstack `playbooks/runtime-forensics.md`，commit `c1a4e9f5775f9230341c4863b8cbf2be90d668d8`，MIT。
