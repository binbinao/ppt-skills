# 2027-ai-outlook 留白页与空版成因审计

- **Issue：** [binbinao/ppt-skills#39](https://github.com/binbinao/ppt-skills/issues/39)
- **审计日期：** 2026-12-22
- **Deck 工作区：** `/Users/jiduobin/Documents/Github/2027-ai-outlook`（11 页，渲染 PNG 2667×1500，位于 `dist/png/slide-01.png` 至 `slide-11.png`）
- **代码基线：** `/Users/jiduobin/Documents/Github/ppt-skills` 主工作区当前内容，包含未提交的 visual v1 改动（`deckkit/visual.py`、`deckkit/checks.py`、`deckkit/layout.py`、`deckkit/renderer.py`、`skills/deck/*`）。本报告只读引用，不修改主工作区。
- **报告分支：** `research/whitespace-audit-2027`

## 结论摘要

1. **内容页确有可避免的大块空版，集中在 03、07、09，其次是 08 与 05 左栏。** 03、07 的 `metrics` 面板占满版心，但文字只占面板上部约 0.19 至 0.65，面板内下方约 35% 恒为空白；09 的 `two_column` 文字在 y≈0.56 结束，到页脚 y≈0.88 之间整页宽带空白，约占页高的 32%；08 的竖向 `process` 文字只用到 x≈0.69，右侧约 22% 页宽整列为空。01 与 11 是 `quiet` 封面与结尾，02 是全出血，属于设计性留白或满版，不计为空版。
2. **内容密度不足是共同前提。** 03、07 只有 3 至 4 条单行指标说明，08 只有 4 条单行时间线说明，09 每栏只有 3 条短要点，实质机制、对比与口径主要留在 speaker notes，未在版面上承担证据。
3. **版式几何把内容不足放大成可见空版。** `metrics_layout` 使用固定 `METRICS_NOTE_H = 1.2` 英寸说明框与固定内容块高度，面板高度始终等于整块版心高度；`two_column` 的要点顶对齐，没有纵向分布或底板；`process` 竖排只按行高均分，不约束横向宽度；v1 的 `composition_role` 又禁止 slide 覆盖 `direction`、`variant`、`surface` 等字段。
4. **`deckkit check` 对空版是盲区。** 现有检查只拒绝估算内容**超过**区域、数量**超过**上限或页面**过短**（少于 12 宽度单位），没有任何最小填充率、面板占用率或渲染后空白检测。该 deck 的检查结果为 `ok: true`，0 error，1 个与留白无关的 `low-resolution-image` warning。
5. **`/deck-review` 有 `Empty Layout` smell 与留白检查项，但属于 judgement call，且最终验收没有把它列为硬阻断。** `.scratch/acceptance/final-review.md` 记录了第 9 页“两栏大块空白”为已修复，但最终 PNG 仍显示 y≈0.56 以下大片空白。

## 方法与复现证据

1. **检查器结果**：在主仓库运行 `deckkit check --json /Users/jiduobin/Documents/Github/2027-ai-outlook`，输出与 `.scratch/acceptance/check.json` 一致：

```json
{
  "ok": true,
  "errors": 0,
  "warnings": 1,
  "issues": [
    {
      "severity": "warning",
      "code": "low-resolution-image",
      "message": "图片 assets/baltic-data-center.jpg 宽 2048px，低于 2x 显示所需 2560px",
      "path": "slides/02-thesis.md"
    }
  ]
}
```

2. **PNG 占用量化**：使用主仓库 `.venv/bin/python` 与 Pillow，以背景色 `#FBFAF7` 为基准，统计每个 2667×1500 PNG 的非背景像素（含卡片/图片，阈值 >4）、墨迹像素（文字与主视觉，阈值 >40），以及版心区域 y=0.3167 至 0.90 内的墨迹覆盖率与行、列空白带。`slide-03.png`、`slide-07.png` 另外按面板 bbox（0.058 至 0.946，0.318 至 0.852）统计面板内文字范围。复现脚本：

```bash
cd /Users/jiduobin/Documents/Github/2027-ai-outlook && \
/Users/jiduobin/Documents/Github/ppt-skills/.venv/bin/python - <<'PY'
from PIL import Image, ImageChops
import glob, os
for f in sorted(glob.glob('dist/png/*.png')):
    im = Image.open(f).convert('RGB'); W,H = im.size
    bgi = Image.new('RGB',(W,H),(0xFB,0xFA,0xF7))
    diff = ImageChops.difference(im,bgi)
    r,g,b = diff.split()
    mx = ImageChops.lighter(ImageChops.lighter(r,g),b)
    nonbg = mx.point(lambda v: 255 if v>4 else 0)
    ink = mx.point(lambda v: 255 if v>40 else 0)
    def frac(img, x0,y0,x1,y1):
        c = img.crop((int(x0*W),int(y0*H),int(x1*W),int(y1*H)))
        return c.histogram()[255]/((x1-x0)*(y1-y0)*W*H)*100
    body_ink = frac(ink,0,0.3167,1,0.90)
    body_nonbg = frac(nonbg,0,0.3167,1,0.90)
    small = nonbg.resize((W//8,H//8)); sw,sh = small.size; px = small.load()
    row = [sum(1 for x in range(sw) if px[x,y])/sw for y in range(sh)]
    col = [sum(1 for y in range(sh) if px[x,y])/sh for x in range(sw)]
    def gaps(arr, thr=0.005):
        res=[]; start=None
        for i,v in enumerate(arr):
            if v<=thr and start is None: start=i
            if v>thr and start is not None:
                if (i-start)/len(arr)>=0.04: res.append((round(start/len(arr),2),round(i/len(arr),2)))
                start=None
        if start is not None and (len(arr)-start)/len(arr)>=0.04:
            res.append((round(start/len(arr),2),1.0))
        return res
    print(os.path.basename(f), f"body_ink={body_ink:.1f}% body_nonbg={body_nonbg:.1f}% row_gaps={gaps(row)} col_gaps={gaps(col)}")
PY
```

3. **版式几何核验**：直接导入当前主工作区 `deckkit.layout` 与 `deckkit.visual`，用 deck 的 `theme.yaml` 计算 `content_top=2.375`、`content_bottom=6.75`、`content_h=4.375`、`content_w=11.933`；`metrics` 3 栏 `col_w=3.74`、`inner_w=3.10`，4 栏 `col_w=2.72`、`inner_w=2.08`；内容块固定高 `1.0 + 0.12 + 0.74 + 0.12 + 1.2 = 3.18` 英寸。
4. **人工目检**：查看 `dist/png/slide-01.png`、`slide-03.png`、`slide-05.png`、`slide-07.png`、`slide-08.png`、`slide-09.png`、`slide-10.png`、`slide-11.png`，并对 02、04、06 以占用量与缩略图判断。

## 逐页量化与判定

| 页 | 类型 | 墨迹占全图 | 版心墨迹覆盖 y=0.3167 至 0.90 | 空白位置与量化 | 判定 |
| --- | --- | --- | --- | --- | --- |
| 01 `01-title.md` | `title` | 2.8% | 不适用（非内容页） | 文字集中在 x=0.05 至 0.47，y≈0.41 至 0.60，右侧与下方大片留白 | 设计性留白，`rhythm_role: quiet` |
| 02 `02-thesis.md` | `image_full` | 98.8% | 98.0% | 全出血照片加遮罩，满版 | 正常 |
| 03 `03-adoption.md` | `metrics` | 5.2% | 4.1% | 3 个面板覆盖版心 75.9%，面板 bbox 0.318 至 0.852；面板内文字 y 为面板高的 0.19 至 0.65，**面板下方约 35% 空白**，右侧内空 25% 至 30%；版心下半 0.68 至 0.88 墨迹仅 1.2% | **空版，优先修复** |
| 04 `04-agent-chart.md` | `chart` | 18.1% | 26.0% | 柱状图占版心下部，y≈0.33 至 0.88；图表区之外无异常空白 | 正常 |
| 05 `05-supply.md` | `image_text` | 23.1% | 35.4% | 右图占 x≈0.56 至 0.95、y≈0.33 至 0.87；左栏 4 条要点只占 y≈0.50 至 0.70，左 1/3 墨迹 4.0%，右 1/3 为 29.4%；左栏上方与下方留白偏多，但整页由右图平衡 | **轻度欠填充（左栏）** |
| 06 `06-constraints.md` | `image_grid` | 32.6% | 49.6% | 2×2 图片网格覆盖版心，行间仅 0.55 至 0.60 的常规间距 | 正常 |
| 07 `07-cost.md` | `metrics` | 5.8% | 5.1% | 4 个面板覆盖版心 73.8%，面板 bbox 0.318 至 0.852；面板内文字 y 为面板高的 0.20 至 0.65，**面板下方约 35% 空白**，右侧内空 17% 至 34%；版心 0.68 至 0.88 墨迹 1.6% | **空版，优先修复** |
| 08 `08-governance.md` | `process` | 4.4% | 3.8% | 竖向时间线文字 x 仅到 0.692，右侧 0.69 至 0.91 整列空白（约 22% 页宽）；4 行在 y≈0.34 至 0.90 均分，每行文字居中于约 1.01 英寸行高，行间呼吸偏大 | **明显欠填充（右半版）** |
| 09 `09-window.md` | `two_column` | 4.0% | 2.9% | 两栏文字在 y≈0.56 结束，**y=0.56 至 0.88 整宽空白**（约 32% 页高、约 56% 版心高度）；版心下半 0.68 至 0.88 墨迹 0.0% | **空版，优先修复** |
| 10 `10-render-check.md` | `image_annotate` | 9.7% | 11.7% | 左侧截图占 x≈0.06 至 0.59、y≈0.32 至 0.88，右侧 3 条标注占 y≈0.42 至 0.79；右下有常规留白 | 正常，轻微右下留白 |
| 11 `11-closing.md` | `closing` | 3.4% | 不适用（非内容页） | 文字从 y≈0.31 起，上方 0 至 0.30 与下方 0.65 至 0.94 留白 | 设计性留白，`rhythm_role: quiet` |

**判据说明：** 版心从 `content_top=2.375` 英寸（y=0.3167）到 `content_bottom=6.75` 英寸（y=0.90），来源为 [deckkit/layout.py:185-215](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py) 与 [deckkit/visual.py:138-199](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/visual.py)。01、11 的 `rhythm_role: quiet` 与 `DESIGN.md` 的“第 1、11 页 quiet”声明一致，见 [slides/01-title.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/slides/01-title.md)、[slides/11-closing.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/slides/11-closing.md) 与 [DESIGN.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/DESIGN.md)。

## 重点页面诊断

### 03 与 07：`metrics` 固定面板高度加固定说明框，面板下方恒空约 35%

- **内容侧**：03 只有 3 条“数值、标签、单行说明”，07 只有 4 条；每条说明为 12pt 单行，例如 `2026 年多数流程已 AI-first`、`2027 年底，当前 20%`。两页的机制解释、口径、对比与 IDC 预测细节都写在 `notes`，见 [slides/03-adoption.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/slides/03-adoption.md) 与 [slides/07-cost.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/slides/07-cost.md)。`DESIGN.md` 要求正文页写清具体机制、指标、场景、案例或对比，并明确“留白用于层次与呼吸，不用大片空白掩盖内容不足”，见 [DESIGN.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/DESIGN.md)。
- **几何侧**：`metrics_layout` 定义固定内容高 `content_h = METRICS_VALUE_H + METRICS_BLOCK_GAP + METRICS_LABEL_H + METRICS_BLOCK_GAP + METRICS_NOTE_H`，其中 `METRICS_VALUE_H=1.0`、`METRICS_LABEL_H=0.74`、`METRICS_NOTE_H=1.2`、`METRICS_BLOCK_GAP=0.12`，并把内容块在整块 `block_h` 中垂直居中，见 [deckkit/layout.py:28-31](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py) 与 [deckkit/layout.py:567-593](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py)。按当前 `theme.yaml` 计算：`block_h` 约 4.02 英寸（扣 1 行视觉页脚后），内容块顶 `value_top` 约 2.80 英寸，`note_top` 约 4.95 英寸，`note_top + note_h` 约 5.98 英寸，而面板底约 6.40 英寸；实际 12pt 说明只占约 0.2 英寸，`note_h=1.2` 中约 1.0 英寸为空，加上面板底部约 0.42 英寸，合计约 1.4 英寸，即面板高 4.02 英寸的约 35%。这与 PNG 实测的面板内文字止于 0.65、下方空白 35% 一致。
- **面板高度与内容无关**：`_add_metric_panel` 以 `geometry.content_h - footer_h` 的整块高度绘制圆角面板，见 [deckkit/renderer.py:290-340](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py) 与 [deckkit/renderer.py:1797-1855](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py)。面板把“内容少的卡片”变成一块显眼的空白底色，是 03、07 视觉上显得“房大屋小”的直接原因。
- **栏宽差异**：4 栏时 `inner_w=2.08` 英寸，3 栏时 `inner_w=3.10` 英寸，07 的 4 个窄卡片使文字行更短，右侧内空最高达 34%；同时 07 的 `caption` 与 `source` 合并为一行页脚，仍只扣约 0.35 至 0.42 英寸。
- **字号未用主题的指标字号**：`theme.yaml` 定义 `sizes.section: 44` 与 `sizes.metric: 72`，`DESIGN.md` 写明 `sizes.metric` 用于指标数字；但 `renderer.py` 的 `metrics` 分支调用 `fit_metric_value_font(value, layout.inner_w, float(sizes["section"]), ...)`，即基准字号是 44pt 而非 72pt，见 [deckkit/renderer.py:1818-1831](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py)、[2027-ai-outlook/theme.yaml](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/theme.yaml) 与 [DESIGN.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/DESIGN.md)。数字偏小进一步放大了面板空感。

### 09：`two_column` 纯文字顶对齐，下方半版无内容承接

- **内容侧**：两栏各 3 条短要点，例如 `IDC：2027 年快速跟随者聚焦供应链运营`、`IDC：63% 欧洲受访者仍要求人工主导`、`推进法务、财务与采购流程改造`，没有表格、面板、时间线或机制段落承接下半版，见 [slides/09-window.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/slides/09-window.md)。
- **几何侧**：`two_column` 的 `editorial` 角色给出 `surface: plain`、`focal_side: left`、`split_bias: balanced`，渲染时两栏标题放在 `content_top` 高 0.55 英寸区域，要点从 `content_top + 0.65` 英寸开始，并直接放入 `available_h - 0.65` 英寸的文本框顶部，没有垂直居中、分布或内容填充，见 [deckkit/renderer.py:984-1075](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py) 与 [deckkit/visual.py:211-225](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/visual.py)。每栏宽 `column_w=5.72` 英寸，16pt 的 3 条短要点估算高度约 1.1 英寸，而可用高度约 4.0 英寸，加上页脚预留后，文字自然止于 y≈0.56。
- **验收记录与现状不符**：`.scratch/acceptance/final-review.md` 记载“第 9 页两栏大块空白……新增 IDC 可见证据、两栏 footer……two_column v1 支持 footer 与预留高度”，并据此记为已修复；但该改动只增加页脚与高度预留，没有改变要点顶对齐与空白分布，最终 PNG 仍显示 y=0.56 至 0.88 的整宽空白，见 [final-review.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/.scratch/acceptance/final-review.md) 与 [dist/png/slide-09.png](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/dist/png/slide-09.png)。

### 08：竖向 `process` 只用左半版，右侧整列为空

- 4 个步骤只有单行说明，文字列 `text_w = content_w - PROCESS_DOT_D - 0.35 = 11.24` 英寸，但实际每行说明长度约 15 至 40 个全角字符，墨迹最右只到 x≈0.692，右侧 x=0.69 至 0.91 为空，见 [slides/08-governance.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/slides/08-governance.md)、[deckkit/layout.py:554-566](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py) 与 [deckkit/renderer.py:1661-1778](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py)。竖向渲染每行高 `available_h / n` 约 1.01 英寸，行内文字垂直居中，但没有任何横向副栏、卡片或注释列，时间线信息也止于单行，导致右半版面缺少视觉重量。
- 第 4 步的说明较长，已接近 x=0.69，但仍未撑满；页面整体墨迹仅 4.4%，是内容页中最低之一。

### 05：左栏文字块偏短，但右图承担了平衡

- 左栏 4 条短要点只占 y≈0.50 至 0.70，左 1/3 墨迹 4.0%，右图占 x≈0.56 至 0.95 的完整主视觉，所以整页不构成“空版”，但左栏上下留白偏多，来源与图片说明在右图下方两行居中，见 [slides/05-supply.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/slides/05-supply.md) 与 [dist/png/slide-05.png](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/dist/png/slide-05.png)。

## 根因分解

### 1. 内容密度：版面只承载结论，机制与证据退到 notes

- 03、07 的 `metrics` 只有 3 至 4 个数字与单行说明；08 的 `process` 每个步骤只有一行说明；09 每栏 3 条短要点。`DESIGN.md` 要求“正文页写清具体机制、指标、场景、案例或对比，不能只列短句提纲”，`claim-first` 的反模式也把“正文页只列几个短句要点，没有机制、指标、场景或例子，读起来像大纲”列为 `Outline Deck`，见 [DESIGN.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/DESIGN.md)、[skills/deck/claim-first/SKILL.md](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/claim-first/SKILL.md) 与 [skills/deck/deck-review/SKILL.md:97](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/deck-review/SKILL.md)。这些规则没有被逐页量化，直接以“能放下”作为完成标准。
- `notes` 承载了页面未展示的机制与口径：例如 07 的 notes 写有 Jevons 悖论、55% 与 20% 对比、67% 与 24% 超预算；03 的 notes 写有 2026 年 4 月 23.5 到年底 43.2、2029 年 60%；08 的 notes 写有 AI Omnibus 生效日与 Annex III 义务细节。这些信息没有转化为页面上可读的证据块，导致页面密度与讲稿密度脱节。
- `design-deck` 的设计阶段允许内容不足时“标记缺口，向用户说明原因，并建议由用户补充内容或回到 `/grill-with-brief`”，但也要求逐页设计列包含“留白与节奏”；当前工作区 `.scratch/` 只有 `acceptance/`，没有 `spec.md` 或逐页设计列可供核对，因此设计期的留白决策无法在本工作区被追溯，见 [skills/deck/design-deck/SKILL.md](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/design-deck/SKILL.md) 与 [ADR 0003](https://github.com/binbinao/ppt-skills/blob/d83191e/docs/adr/0003-deck-design-stage.md)。

### 2. 布局几何：模板按“不溢出”设计，没有按“充实”设计

| 版式 | 几何事实 | 对留白的影响 | 来源 |
| --- | --- | --- | --- |
| `metrics` | 面板高度恒等于 `content_h - footer_h`；内容块固定 3.18 英寸，说明框固定 1.2 英寸；内容块在面板内居中；4 栏内宽 2.08 英寸、3 栏内宽 3.10 英寸 | 面板下方恒留约 35% 空白；单行说明占不满 1.2 英寸说明框；栏越窄右侧越空 | [deckkit/layout.py:28-31](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py)、[deckkit/layout.py:567-593](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py)、[deckkit/renderer.py:1797-1855](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py) |
| `two_column` | 标题后要点顶对齐到 `content_top + 0.65`；`plain` 不加底板；只有 `panel` 才调用 `_add_card`；没有垂直分布或最小填充 | 3 条短要点只占上部，下面整片空白；`editorial` 角色固定 `plain`，页面不能自行加底板 | [deckkit/renderer.py:984-1075](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py)、[deckkit/visual.py:211-225](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/visual.py) |
| `process` | 竖向 `text_w` 接近整版宽，行高按 `available_h / n` 均分；横向才按节点均分宽度；每步只有“标题 + 一行说明” | 竖向时间线文字只占左部，右部整列无内容；行高固定均分，短说明周围产生行间空白 | [deckkit/layout.py:554-566](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py)、[deckkit/renderer.py:1661-1778](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py) |
| `image_text` | 图片固定高度 `IMAGE_TEXT_IMAGE_H=4.8` 英寸；左栏要点最多 4 条且每页仅 4 行 | 左栏短要点在纵向空间中偏短，但右图提供主视觉重量，整体不形成空版 | [deckkit/layout.py:15](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py)、[deckkit/renderer.py:1400-1495](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py) |
| `image_annotate` | 图片约占 62%，图例在右约 38%，有最大高度与每项 2 行限制 | 10 页右侧有常规留白，但截图主体与标注撑起页面，不构成空版 | [docs/adr/0004-image-led-slide-layouts.md](https://github.com/binbinao/ppt-skills/blob/d83191e/docs/adr/0004-image-led-slide-layouts.md)、[deckkit/renderer.py:1310-1400](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py) |

### 3. design-deck 与 DESIGN.md 约束：有原则，无逐页门槛

- `DESIGN.md` 把留白与节奏、内容密度、禁止空洞版面写成原则，例如“留白用于层次与呼吸，不用大片空白掩盖内容不足；内容不够时补证据、改用表格、图表、双栏、流程或指标面板，或合并页面”，并规定低密度页面（`section`、`statement`、`quote`、`big_number`）合计不超过 10% 至 15%，见 [DESIGN.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/DESIGN.md)。
- 但该约束只约束“低密度页面类型”的数量，不约束 `metrics`、`process`、`two_column`、`cards` 这类形式上是“硬视觉载体”的页面内容所占面积。`design-deck` 要求内容页视觉载体非纯文字，并给出逐页设计列，但没有定义“页面内容至少填充多少版心”的可验收阈值，见 [skills/deck/design-deck/SKILL.md](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/design-deck/SKILL.md)。
- `deck-review` 的 Design/Standards 检查清单明确要求“页面是否因内容不足出现可避免的大块空白”，smell baseline 也列出 `Empty Layout`，但同一份 skill 说明 smell 始终是 judgement call，且“不重复报告确定性检查”，见 [skills/deck/deck-review/SKILL.md:73](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/deck-review/SKILL.md) 与 [skills/deck/deck-review/SKILL.md:97](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/deck-review/SKILL.md)。最终验收报告的 11 项检查覆盖字体、溢出、图片、对比度、角色、缺图、claim、指标不换行、证据同屏、渲染后检查与页数主题，唯独没有空白占用率或逐页留白量化项，见 [final-review.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/.scratch/acceptance/final-review.md)。

### 4. deckkit 检查：只检查“过多”与“溢出”，不检查“过少”与“空”

- `check_text` 只在估算高度 `estimated > height + 0.05` 时报 `text-overflow` error，内容远小于区域不会触发任何问题，见 [deckkit/checks.py:920-940](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)。
- `metrics` 分支只检查指标数 2 至 4、数值是否放得下、值是否超过 12 字符、标签与说明是否溢出，见 [deckkit/checks.py:1551-1590](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)。它不检查 `note_h=1.2` 是否被用满，也不检查面板下方空白。
- `process` 分支只检查步骤数 2 至 5、空步骤、单步说明超过 2 行 warning、节点高度是否溢出，见 [deckkit/checks.py:1494-1549](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)。08 的 4 步单行说明全部合法。
- `two_column` 分支只检查栏内要点是否溢出、总条数是否超上限、单条是否短于 `min_bullet_chars=12`，见 [deckkit/checks.py:1605-1650](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py) 与 [deckkit/checks.py:952-963](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)。09 的每条要点宽度均超过 12，且估算高度小于可用区域，所以通过。
- 低密度比例检查只统计 `LOW_DENSITY_TYPES = {"section", "statement", "quote", "big_number"}`，见 [deckkit/checks.py:117](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)、[deckkit/checks.py:810-824](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py) 与 [deckkit/checks.py:1809-1828](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)。`metrics`、`process`、`two_column` 都不在低密度集合中，空版因此不会被计入低密度比例。
- `visual-page-ratio` 把 `metrics`、`process`、`cards` 计为硬视觉载体，见 [deckkit/checks.py:120-126](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py) 与 [deckkit/checks.py:1848-1858](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)，所以 03、07、08 反而帮助提升视觉页比例，进一步掩盖空版。
- 现有检查不读取 PNG 像素，不做渲染后空白检测；`deckkit render` 只生成文件，不把渲染结果回送给检查器，见 [deckkit/renderer.py](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py) 与 [docs/adr/0004-image-led-slide-layouts.md](https://github.com/binbinao/ppt-skills/blob/d83191e/docs/adr/0004-image-led-slide-layouts.md)。

## deckkit 当前能确定性检测与不能检测的内容

### 能确定性检测

- slide frontmatter、必填字段、`claim`、`notes`、占位符、页数与缺失 slide，见 [deckkit/checks.py](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)。
- 文本、标题、claim、表格、图片网格、图片标注的估算溢出与区域上限，见 [deckkit/layout.py](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py) 与 [deckkit/checks.py:847-940](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)。
- 列表条数、卡片条数、步骤数、指标数、标题行数、表格行列数、单元格长度等上限，见 [deckkit/checks.py:941-963](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py) 与 [deckkit/checks.py:1380-1590](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)。
- 低密度页面类型比例（仅 `section`、`statement`、`quote`、`big_number`）、连续纯文字页、连续图片页、连续 peak、视觉页比例，见 [deckkit/checks.py:1809-1858](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)。
- 最短要点 warning（仅 `bullets` 与 `two_column`，`min_bullet_chars=12`），见 [deckkit/checks.py:952-963](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/checks.py)。
- 图片存在、格式、分辨率启发式、alt、caption、source、CREDITS、manifest、对比度、角色合法性与禁止字段，见 [docs/adr/0004-image-led-slide-layouts.md](https://github.com/binbinao/ppt-skills/blob/d83191e/docs/adr/0004-image-led-slide-layouts.md) 与 [skills/deck/claim-first/SLIDE-FORMAT.md:449-453](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/claim-first/SLIDE-FORMAT.md)。

### 不能确定性检测

- 页面上是否存在可避免的大块空白、面板内文字是否只占上部、版心下半是否为空；没有最小内容高度、最小填充率或渲染像素占用检查。
- `metrics` 的固定说明框是否被用满、`two_column` 的要点是否垂直失衡、`process` 的竖向时间线是否浪费右半版。
- `cards`、`metrics`、`process`、`two_column` 是否内容过少；它们不在低密度类型集合内，只有溢出方向检查。
- 渲染后的真实换行、字体回退、重叠与裁切；估算模型与 LibreOffice 渲染可能偏差，检查器不读取 PNG。
- 内容质量与证据充分性，例如要点是否只是提纲、指标说明是否承载机制、claim 是否空洞；这些仍是 review 的判断项。

## v1 theme 角色与模板是否限制视觉填充

- **角色有限**：当前 `theme.yaml` 仅有 3 个 `composition_roles`：`editorial`（standard、left、balanced、plain、vertical）、`editorial-right`（standard、right、balanced、plain、horizontal）、`impact-left`（dominant、spacious、left、balanced、plain、horizontal），见 [2027-ai-outlook/theme.yaml](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/theme.yaml)。没有任何 `compact` 密度角色、没有 `surface: panel` 角色，也没有面向 `metrics` 或竖向 `process` 的填充/对齐轴。
- **禁止逐页覆盖字段**：v1 下 slide 文件禁止写 `ratio`、`variant`、`columns`、`direction`、`image_side`、`image_ratio`、`fit`、`focus`、`scrim`、`align`、`frame`、`overlay`、`style` 等字段，见 [deckkit/visual.py:92-117](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/visual.py) 与 [skills/deck/claim-first/SKILL.md](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/claim-first/SKILL.md)。因此 09 不能单页切换到 `variant: panel` 或非 50:50 比例，08 不能单页改 `direction` 或加装饰参数，除非在 `theme.yaml` 新增角色并改 slide 的 `composition_role`。
- **角色字段对渲染的实际作用面有限**：`density_factor` 只缩放 `gap`、`card_gap`、`card_padding`，见 [deckkit/visual.py:171-175](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/visual.py)；`two_column` 的 `surface` 只从角色读取；`process` 的 `flow` 只从角色读取；`metrics_layout` 完全不读取 `composition_role`，面板高度与说明框高度都是常量；`two_column` 的要点也没有纵向对齐轴。即使新增 `compact` 角色，也无法改变 03、07 的固定 `METRICS_NOTE_H` 空白或 09 的顶对齐空白。
- **模板固定项**：`metrics` 面板总高度、`METRICS_NOTE_H=1.2`、`two_column` 标题后 0.65 英寸固定间距、`process` 行高均分、`image_text` 固定 `IMAGE_TEXT_IMAGE_H=4.8` 都是模板常量，不在 theme token 或角色轴中，见 [deckkit/layout.py:13-31](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py) 与 [deckkit/renderer.py:984-1075](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py)。
- **主题字号未贯通**：`sizes.metric: 72` 存在于主题，但 `metrics` 渲染以 `sizes.section: 44` 作为基准，见 [deckkit/renderer.py:1818-1831](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py) 与 [2027-ai-outlook/theme.yaml](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/theme.yaml)。`DESIGN.md` 对 `sizes.metric` 的用途声明与实际渲染不一致，见 [DESIGN.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/DESIGN.md)。

## 最小可行改动选项与迁移风险（事实记录，不替用户决策）

### 内容与设计层选项

1. **补足页面证据密度**：为 03、07 增加可上屏的机制、口径或对比块，例如把 notes 中的 55% 与 20%、67% 与 24%、2026 年 4 月到年底的 23.5 到 43.2 转为第二组指标或图表；为 09 增加表格、对比面板或具体流程案例；为 08 把时间线说明扩展为两行或有结构的副栏。约束是不得为了填版补造证据，来源与口径必须同步进入 `source` 或页脚，见 [DESIGN.md](file:///Users/jiduobin/Documents/Github/2027-ai-outlook/DESIGN.md) 与 [skills/deck/design-deck/SKILL.md](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/design-deck/SKILL.md)。
2. **合并页面或改用高密度版式**：把信息量不足的页面合并，或用 `table`、`chart`、`cards`、双栏面板等现有类型承载；现有 `two_column` 的 `panel` 变体只在 legacy 字段或角色 `surface: panel` 下可用，当前主题没有 panel 角色。
3. **补建或恢复 spec 设计列**：当前工作区缺少 `.scratch/<slug>/spec.md`，无法核对每页 `版式`、`留白与节奏` 与 `素材/图表规格` 是否落实，见 [skills/deck/design-deck/SKILL.md](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/design-deck/SKILL.md) 与 [ADR 0003](https://github.com/binbinao/ppt-skills/blob/d83191e/docs/adr/0003-deck-design-stage.md)。

### 布局与代码层选项

1. **metrics 几何调整**：把面板高度改为内容驱动或允许面板底部收缩；减小 `METRICS_NOTE_H` 或允许说明占两行；把 `sizes.metric` 贯通到 metrics 数值渲染；为 4 栏设置最小内宽或切换 2×2 布局。涉及 [deckkit/layout.py:28-31](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py)、[deckkit/layout.py:567-593](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py)、[deckkit/renderer.py:1797-1855](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py) 与 `tests/test_image_layouts.py`、`tests/test_renderer.py`。
2. **two_column 填充**：增加要点纵向分布或垂直居中轴，或把可用区域做成内容驱动的面板；给 `composition_role` 增加 `surface: panel` 或对齐轴。涉及 [deckkit/renderer.py:984-1075](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py) 与 [deckkit/visual.py:92-117](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/visual.py)。
3. **process 竖向宽度**：把竖排的 `text_w` 限制到版心一部分或增加右侧栏位；或允许通过角色 `flow: horizontal` 切换横向流程，但需要新增语义匹配的角色并迁移 slide 的角色引用。涉及 [deckkit/layout.py:554-566](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/layout.py) 与 [deckkit/renderer.py:1661-1778](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/renderer.py)。
4. **检查器增加欠填充规则**：在估算层比较内容高度与区域高度、在渲染层抽样 PNG 版心占用，或在 `metrics`、`process`、`two_column`、`cards` 中加入最小填充率 warning/error；需要同步 [skills/deck/claim-first/SLIDE-FORMAT.md](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/claim-first/SLIDE-FORMAT.md) 与测试，并遵循仓库 `AGENTS.md` 的“新增或修改 slide 类型、检查规则、CLI 行为时同步更新文档与 tests”约定，见 [AGENTS.md](file:///Users/jiduobin/Documents/Github/ppt-skills/AGENTS.md)。
5. **review 增加量化门禁**：在 `/deck-review` 的 Design/Standards 轴要求逐页给出空白带比例、面板内文字范围与判定，并把可避免空版列为阻断项或必须解释的例外；当前 `Empty Layout` 只是 smell，见 [skills/deck/deck-review/SKILL.md:73](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/deck-review/SKILL.md) 与 [skills/deck/deck-review/SKILL.md:97](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/deck-review/SKILL.md)。

### 迁移风险

- **向后兼容**：`deckkit` 采用 additive 演进，ADR 0002 与 ADR 0003 要求旧 deck 无需修改即可继续；新增检查若直接报 error 会让既有 deck 失败，配置为 warning、默认关闭或按 deck 类型选择更符合现有模式，见 [ADR 0003](https://github.com/binbinao/ppt-skills/blob/d83191e/docs/adr/0003-deck-design-stage.md) 与 [skills/deck/claim-first/SLIDE-FORMAT.md:460-480](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/claim-first/SLIDE-FORMAT.md)。
- **v1 角色迁移**：新增角色或新轴需要更新 `theme.yaml`、`DESIGN.md`、所有 slide 的 `composition_role` 引用与 `tests/test_visual_v1.py`；v1 禁止逐页覆盖字段，不能只在单页修补，见 [deckkit/visual.py:92-117](file:///Users/jiduobin/Documents/Github/ppt-skills/deckkit/visual.py)。
- **渲染回归**：调整 `METRICS_NOTE_H`、`sizes.metric`、`two_column` 对齐或 `process` 宽度会改变所有同类型页面的几何与溢出估算，可能触发新的 `text-overflow` 或图片分辨率 warning，需要同步更新布局测试、示例 deck 与渲染验收。
- **估算与像素偏差**：检查器基于字符宽度估算，真实字体与 LibreOffice 换行可能不同；若新增 PNG 占用门禁，需要固定渲染环境与阈值，避免不同字体或平台造成误报，现有检查器已明确不检查字体可用性，见 [skills/deck/claim-first/SLIDE-FORMAT.md:524](file:///Users/jiduobin/Documents/Github/ppt-skills/skills/deck/claim-first/SLIDE-FORMAT.md)。
- **内容与证据边界**：为了填充版面而补内容存在补造证据或引入与 claim 无关素材的风险，`DESIGN.md` 明确禁止装饰性视觉与为版式补造证据，需与来源、credits、claim 核对同步进行。

## 证据文件索引

- 渲染 PNG：`/Users/jiduobin/Documents/Github/2027-ai-outlook/dist/png/slide-01.png` 至 `slide-11.png`（重点：`slide-03.png`、`slide-07.png`、`slide-08.png`、`slide-09.png`、`slide-05.png`）
- 检查结果：`/Users/jiduobin/Documents/Github/2027-ai-outlook/.scratch/acceptance/check.json`
- 验收报告：`/Users/jiduobin/Documents/Github/2027-ai-outlook/.scratch/acceptance/final-review.md`
- 渲染清单：`/Users/jiduobin/Documents/Github/2027-ai-outlook/.scratch/acceptance/render-files.txt`
- 设计文档与主题：`/Users/jiduobin/Documents/Github/2027-ai-outlook/DESIGN.md`、`/Users/jiduobin/Documents/Github/2027-ai-outlook/theme.yaml`
- Slides：`/Users/jiduobin/Documents/Github/2027-ai-outlook/slides/03-adoption.md`、`05-supply.md`、`07-cost.md`、`08-governance.md`、`09-window.md`
- 代码与 skills：主工作区 `/Users/jiduobin/Documents/Github/ppt-skills` 的 `deckkit/layout.py`、`deckkit/renderer.py`、`deckkit/checks.py`、`deckkit/visual.py`、`skills/deck/*`、`tests/test_visual_v1.py`
- 对应 issue：[binbinao/ppt-skills#39](https://github.com/binbinao/ppt-skills/issues/39)
