## JUnit 测试变化

基准 **6** 个用例 · 本次 **7** 个用例

新增失败 **2** · 恢复通过 **1** · 转为跳过 **1** · 新增用例 **1** · 本次缺失 **1** · 其他状态变化 **1**

| 变化 | 类名或套件 | 用例 | 基准 | 本次 |
| --- | --- | --- | --- | --- |
| 新增失败 | tests.test&#95;cache | test&#95;concurrent&#95;writes | — | error |
| 新增失败 | tests.test&#95;cache | test&#95;reads&#95;cached&#95;value | passed | failed |
| 恢复通过 | tests.test&#95;cache | test&#95;expired&#95;key | failed | passed |
| 转为跳过 | tests.test&#95;cache | test&#95;invalid&#95;ttl | passed | skipped |
| 新增用例 | tests.test&#95;cache | test&#95;empty&#95;cache | — | passed |
| 本次缺失 | tests.test&#95;cache | test&#95;clear&#95;all | passed | — |
| 其他状态变化 | tests.test&#95;cache | test&#95;external&#95;cache | skipped | passed |
