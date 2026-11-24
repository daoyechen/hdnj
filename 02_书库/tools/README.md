# 书库工具

| 文件 | 用途 |
|---|---|
| `pdfpage.swift` | 从 PDF 渲染任意页／局部为 PNG。`pdfpage <pdf> <页> <scale> <out.png> [cx cy cw ch]`，crop 单位是点，cy 从顶算 |
| `render_all.swift` | 整本逐页渲染 |

编译：

```bash
swiftc -O pdfpage.swift -o /tmp/pdfpage
/tmp/pdfpage 02_书库/NAS/01_原刻影印/灵枢/<底本>.pdf 50 2 /tmp/p50.png
```

**已验证可重建**：P11 回传里的 179 页整页图（2376×2026）用本脚本从 NAS 底本重渲第 50 页，
sha256 逐字节相同。所以派生物不必入库、不必囤，需要时重渲即可。

本脚本原作者为 P11 承接人（2026-11-24 回传），主场验证通过后收进书库工具层。
