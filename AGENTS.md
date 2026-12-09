# AGENTS.md — Sports Centre Management System

给后续维护者 / AI agent 的项目约定。**重点是评分标准（rubric）与代码中的对应位置**。
这是一份大一作业，所有实现都必须保持简单、可读，不要用高级框架或复杂写法。

数据存在 `sports_centre_data.json`（删掉即重置演示数据）；coaching 的记录单独存在
`coaching_data.txt`

## 结构

- `main.py` — `SportsCentreStore`（统一 JSON 读写）+ `ProgramFormat`（注册 5 个 Tab，统一刷新/保存）。
- `Utils.py` — 共享常量、辅助函数、`Tab` 基类。
- `court_booking.py` / `coaching.py` / `Finance.py` / `membership.py` / `PlayerRanking.py` — 五个模块，每个一个 Tab 类。

共享约定：所有共享内容从 `Utils` 导入，**不要从 `main.py` 导入**（会循环导入）。
日期控件统一用 `tkcalendar.DateEntry`
付款分类统一为四个：`Court Rental`、`Coaching`、`Retail`、`Membership`（Finance 保留
`Membership Fee` 等旧名称的兼容映射）。

## Rubric 对照表

| 评分项 | 要求 | 代码中的实现 |
| --- | --- | --- |
| Selection | 正确使用 if-else 和 **match** 语句 | 五模块大量 `if/else`；`Finance.checkout()` 的支付方式 `match`；`coaching.make_session()`、`coaching.search_sessions()` 的 `match` |
| Loop | 正确使用 **for** 和 **while** | `for` 遍历产品/购物车/付款/比赛/表格（几乎每个模块）；`while` 见 `Finance.find_product()`、`Finance.remove_from_cart()`、`coaching.generate_id()` |
| String Processing | 字符串处理恰当 | `Finance.parse_choice()`（`split/strip/int`）、`Utils.parse_id()`、`membership.valid_phone()`（`replace/isdigit/startswith`）、`coaching` 文件行的 `split("|")`、报表 `f-string`/`join`/对齐、`lower().strip()` 搜索 |
| File Processing | 有文件读和写 | `main.SportsCentreStore.load/save()`（JSON）；`Finance.export_report()/load_report()`（txt）；`coaching.load_sessions()/save_sessions()`（txt） |
| Collections | list 使用恰当 | 购物车 `__cart`、members/bookings/payments/players/matches 等列表；`coaching.sessions` |
| Collections | set / tuple / dict 使用恰当 | `set`：`KNOWN_CATEGORIES`、购物车 ID 去重、coach 去重；`tuple`：`CATEGORIES`、`SPORTS`、`PAYMENT_METHODS`、购物车条目；`dict`：`PLANS`、`summarise()` 的 totals、排名/基础评分记录、数据表行映射 |
| Functions | 自定义函数使用恰当 | 模块级辅助函数：`is_valid_date`、`find_product`、`get_age`、`valid_phone`、`make_session`、`generate_id`、`build_coach_summary` 等；以及各类方法 |
| Encapsulation | 封装恰当 | `SportsCentreStore.__data` + `data` property；`FinanceTab.__cart` + 只读 `cart` property；`coaching.Session` 的私有字段 + getter/setter；`BookingTab.__cell_info` |
| Inheritance | 继承恰当 | `Utils.Tab` 是基类，五个 Tab 全部继承它并覆写 `refresh()`；`coaching.Session → PrivateSession / GroupClass`；`court_booking.BookingDateEntry → tkcalendar.DateEntry` |
| GUI | 界面一致、友好且完整 | 五个 Tab 用左侧 Notebook；统一 `Utils` 的颜色/字体/样式；`make_table`、`Primary/Danger.TButton`、`DateEntry`；按功能再分内部 Notebook（Billing 分 POS 和日报） |
| Exception Handling | 完整且恰当 | 输入校验 `ValueError/TypeError/AttributeError`；文件 `OSError/IOError`；损坏数据行用 `IndexError` 跳过；统一弹窗 `Tab.show_warning()/show_info()/ask_yes_no()` |
| Comments | 单行 + 多行注释，简洁、 reflective、易读 | 每个文件顶部模块说明；函数/类 docstring；关键行的简短 `#` 注释（如 while 查找、set 去重、别名映射） |
| Execution | 按用户手册可执行 | 见 `USER_MANUAL.md`；`python main.py` 应能打开五个 Tab 并完成各模块基本操作 |

## 必须保持的继承约定

新增或修改任何模块 Tab 时：

1. `class XxxTab(Tab)`；
2. 构造函数第一行 `super().__init__(notebook, store, on_refresh, title="  标签名")`；
3. 不要自己创建 `self.frame` 或调用 `notebook.add()`；
4. 覆写 `refresh()`，由 `main.refresh_all()` 统一调用（先刷新全部 Tab，再保存数据）；
5. 弹窗、清表统一用继承来的 `self.show_warning / show_info / ask_yes_no / clear_table`。

## 数据键归属（避免模块互相踩数据）

- 公共：`next_id`、`members`、`bookings`、`payments`（`main.py` 的 store 负责）
- Finance：`products`；报表文件 `revenue_report_YYYY-MM-DD.txt`
- Membership：`players`
- Ranking：`matches`、`rankings`、`base_rankings`（以 `players` 为唯一数据源，Elo 结果回写 player 记录）
- Coaching：`coaching_data.txt`，付款写入 `payments` 的 `Coaching` 分类
