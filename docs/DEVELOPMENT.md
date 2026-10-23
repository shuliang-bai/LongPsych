# 开发与验证

从工程根目录运行：

```bash
python -m longpsych.cli models
python pipeline.py prepare --config examples/dsem/config.json
python -m unittest tests.test_longpsych -v
```

GUI入口是launch.py；无需修改JSON。默认命令行示例会在examples/dsem/demo_output建立运行，重复prepare会拒绝覆盖。若仅为演示再次运行，应换输出位置。

契约在core/contracts.py；ModelRegistry检查接口及API版本；bootstrap是当前唯一注册DSEM的组合入口。增加插件不应往Workflow加入model-id判断。

目前get_required_inputs是模型声明，还没有自动生成通用GUI表单；窗口保留DSEM固定表单。通用数据导入与变量映射还未从插件legacy流程完整抽取。下一批应按架构文档M3-M5执行，而不是增加未验证统计模型。

自动测试的Mplus输出是tests/test_longpsych.py中明确标记的合成夹具；POSIX进程测试是临时测试替身。它们只证明软件流程和解析约定，不证明DSEM估计正确。

不要直接改变已保存运行中的data/input.csv、analysis_spec.json、model.inp、model.dat。改变数据或模型需建立新运行。代码版本发生变化时使用旧版本完成旧运行，或设计显式迁移，不绕过哈希检查。

异常中断后可能留下.run.lock。先确认相关分析进程已停止，再删除锁文件；不要同时操作同一个项目。Mplus实际运行目前没有GUI取消按钮，等待完成后关闭。

报告包为明确白名单，不含原始数据和ID映射。但报告表格仍可能包含研究敏感信息，软件不做匿名性认证。
