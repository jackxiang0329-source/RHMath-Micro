# Lean 4 形式化核验第一阶段

固定 Lean 4.19.0，使用官方 Elan 安装方式，不依赖完整 Mathlib。新增 Bézout 公因数线性组合与路径势函数加和的通用引理，以及由六类已核验证书生成的闭合整数/自然数命题。生成代码只插入范围受限的整数，绝不执行教师或用户提供的 Lean 字符串。使用内核检查的 decide，而非 sorry、额外 axiom 或 native_decide；CI 还要求错误命题被拒绝。

```bash
python -m unittest discover -s tests -p 'test_lean_export.py' -v
python -m rhmath_micro.lean_export
lean lean/CertificateSoundness.lean
lean artifacts/lean/Generated.lean
```

计划六类各五题共 30 个闭合算术命题；真实通过数以 CI 为准。注意：生成命题只覆盖具体证书的算术条件，图结构合法性等由 Python 验证器处理；不等同于完整形式化一般 CRT、矩阵逆、最大流或任意自然语言竞赛证明。通用引理是否编译通过须实测，不隐瞒错误。
来源：[Lean 工具链管理](https://lean-lang.org/doc/reference/latest/Build-Tools-and-Distribution/Managing-Toolchains-with-Elan/)、[官方安装](https://lean-lang.org/install/manual/)。
后续建立完整定理陈述、证明搜索、形式化前提审计和非模板竞赛评测。
