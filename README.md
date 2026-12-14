# JUnit Diff

对比两次 CI 的 JUnit XML 报告，找出这次新增了哪些失败、哪些测试恢复通过、以及哪些用例没有出现在本次报告里。已知失败只要状态相同，就不会重复出现在差异里。

## 运行示例

需要 Python 3.9 或更新版本，仅使用标准库。在仓库目录执行下面的命令。

```sh
python junit_diff.py examples/baseline.xml examples/current.xml -o diff.md
```

这个例子会写入 [Markdown 报告](examples/diff.md) 并退出 `1`。有两条新增失败，其中一条是原来通过的用例回归，另一条是新用例报错。还有一条旧失败恢复通过，以及一条用例在本次报告中缺失。

## 接入 CI

基准使用主分支或上一轮 CI 留存的 JUnit XML。本次使用当前任务生成的 XML。两份报告应来自相同的测试范围和配置，否则分片、过滤器或环境差异也可能表现为用例缺失。

在 pytest 中可用 `python -m pytest --junitxml=current.xml` 生成报告。如果测试命令失败后仍需要比对，配置比对步骤继续执行，并确保它能拿到两份文件。[pytest 文档](https://docs.pytest.org/en/stable/how-to/output.html#creating-junitxml-format-files)

以下步骤适用于 GitHub Actions，假定工作目录已有脚本和两份报告。差异会出现在运行摘要里，新增失败会让此步骤失败。[GitHub Actions 运行摘要文档](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands#adding-a-job-summary)

```yaml
- name: Compare JUnit reports
  if: ${{ !cancelled() }}
  shell: bash
  run: python junit_diff.py baseline.xml current.xml >> "$GITHUB_STEP_SUMMARY"
```

| 退出码 | 含义 |
| --- | --- |
| `0` | 比对完成，未触发门禁 |
| `1` | 新增失败，或者启用 `--fail-on-missing` 后发现本次缺失用例 |
| `2` | 参数、报告格式或读写出错 |

## 比对规则

- 接受 `testsuite` 或 `testsuites` 根元素，支持嵌套套件及 XML 命名空间。以报告中的 `testcase` 明细为准。
- 按 `classname` 和 `name` 匹配。缺少 `classname` 时用套件路径和用例名。单份报告中标识重复会报错。重命名会显示为旧用例缺失和新用例出现。
- 用例含 `error`、`failure` 或 `skipped` 子元素时，按该顺序判定状态。其余用例视为通过。持续失败时从 `failed` 变为 `error` 会列为其他状态变化。
- 从通过或跳过变成失败或报错，以及新用例失败或报错，均计入「新增失败」。已有失败改为跳过单独列出。
- 默认向标准输出写入 UTF-8 Markdown。用 `-o` 可保存文件，已有同名报告会更新。报告展示测试标识和状态。

采用 [MIT 许可证](LICENSE)。
