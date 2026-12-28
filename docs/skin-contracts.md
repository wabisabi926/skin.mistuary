# 皮肤隐式契约（窗口属性 / 皮肤设置 / 控件 ID）

审查报告 §2 提到：皮肤大量依赖"数字控件 ID + `Window(home).Property(...)` + 皮肤设置"
这三类隐式契约，XML 解析检查发现不了，改导航或模态窗口时容易回归。
这份文档把主要契约集中记下来，改相关代码前先看一眼。

生成方式：`grep` 全仓库 `xml/*.xml` 的 `SetProperty/ClearProperty/Window(home).Property`、
`Skin.Set*/HasSetting/String`，再人工归类。数字是"出现次数"，不是权威计数。

---

## 一、窗口属性（`Window(home).Property`）

全部挂在 **Home 窗口**上（`SetProperty(x,v,home)` 的第三个参数就是窗口名）。
其它窗口要读必须写 `Window(home).Property(x)`，不要用裸 `Window.Property(x)`——
裸写法会落到 `GetActiveWindowOrDialog()`，在非模态对话框里读不到。

| 属性 | 谁写 | 谁读 | 生命周期 |
|---|---|---|---|
| `Home.Section` | 首页顶部导航的 `<onfocus>`（`SetProperty(Home.Section,<section>,home)`） | 8 个文件（Home / Includes_Home / 各种 Hero） | 常驻；`onload` 只在为空时选默认焦点 |
| `Home.FileReturnControl` | `Home.xml` 的 `<onunload condition="Window.Next(filemanager) + Control.HasFocus(N)">` | `Home.xml` 的 `<onload condition="Window.Previous(filemanager) ...">` | **进入文件管理器时写，回首页时读并清空**；`<onunload>` 里还有一条无条件 Clear 防残留 |
| `Home.SharedRandomFanart` / `.SessionPath` | `onunload`（离开去 filemanager 时） | 搜索、收藏、文件管理器的共享背景 | 会话级，切窗口时重建 |
| `Home.LastMovieFanart` / `Home.LastTVShowFanart` | 媒体库视图 | 首页背景 | 常驻，用于"没有新 fanart 时沿用上一张" |
| `Home.movies.Hero/Page/Row`、`Home.tvshows.*` | `SetProperty(Home.$PARAM[section].*)` 动态拼名 | 首页分组导航 | 常驻；注意是**动态属性名**，grep 静态字符串搜不到 |
| `Search.ActiveType` / `NumbersVisible` / `KeyboardHidden` / `SettingsTransition` | 搜索抽屉的键盘/数字区交互 | 搜索抽屉 | 每次开抽屉重建，关闭时 Clear |
| `VideoInfo.More` / `VideoInfo.FanartSource` | 详情页"更多"按钮 | 详情页 | 对话框级 |
| `MovieSetDialog.SetId/SetName/SourceFanart` | 合集对话框 | 合集对话框 + 影片列表 | 关闭时 Clear |
| `settingsdialog_header/content` | 设置对话框入口 | 设置对话框 | 打开时写，关闭时 Clear |
| `TextViewer_Header/Text` | 文本查看器 | 文本查看器 | 打开时写 |
| `VideoOSDPlaylist.FocusControl` / `CloseOSD` | OSD 播放列表 | OSD | 关闭时 Clear |
| `infobackground` / `fanart` | 多个窗口 | 背景层 | 常驻，最容易被别处覆盖 |
| `NaraMediaMenu.Browse` | — | — | 只在 `onunload` 里 Clear，是**历史残留** |
| `Mistuary.TechFlags.DBID / .HdrType / .HdrLabel / .HdrDetail` | helper `action=techflags`（详情页 onload） | `Includes_VideoTechnicalFlags`（Kodi 22 图标 / Kodi 21 文字胶囊），按 DBID 校验防串项 | 详情页打开时覆盖写；剧集写代表集 DBID |
| `Mistuary.TechFlags.Playing.Dbid / .HdrType / .HdrLabel` | helper service（`onAVStarted` 起线程、停止 / 结束清空） | `Includes_VideoOSD` 的 `VideoOSDHdrTypeVar` | 播放期间，停止时 Clear |

**新增属性时的规矩**：写在 Home 上就一律带 `,home`；对话框关闭路径里必须有 `ClearProperty`，
否则下次打开会沿用上一次的值（`VideoOSDPlaylist.FocusControl` 就是关闭时 Clear 的例子）。

---

## 二、皮肤设置（`Skin.String` / `Skin.HasSetting` / `Skin.SetBool`）

Kodi 的皮肤设置名是**大小写敏感的字符串**。本皮肤踩过 `autoscroll` / `AutoScroll` 的坑，
写入端和读取端必须逐字一致。`Settings.xml` 里 `<setting>` 数量为 0，
所以所有开关都是皮肤自己用 `Skin.Set*/ToggleSetting` 管理的。

| 分组 | 键 | 说明 |
|---|---|---|
| 首页菜单 | `HomeMenuNoMovieButton`、`HomeMenuNoMusicButton`、`HomeMenuNoTVButton`、`HomeMenuNoTVShowButton` | 隐藏顶部导航项；`NaraHomeMenuDefaultsMusicTVOff` 是"首次运行给音乐/电视默认关掉"的一次性标记 |
| 首页小组件 | `home_no_<section>_<widget>_widget`（约 22 个） | 逐个小组件的开关，命名规则固定为 `home_no_` + 段名 + 组件名 + `_widget`；例外：`home_movies_unwatched_widget` / `home_tvshows_unwatched_widget` 是正向开关，默认关 |
| 视觉 | `no_fanart`（12 处读取）、`hide_background_fanart`、`animate_background_fanart`、`hide_mediaflags`、`hide_techflag_icons`、`show_musicvideoposter` | 背景与媒体标识开关 |
| 播放 | `autoscroll`、`OSDAutoClose`、`OSDAutoCloseTime`、`MusicOSDAutoClose`、`MusicOSDAutoCloseTime`、`nara_cast_open` | 自动滚动 / 视频 OSD 自动关闭 / 音乐 OSD 自动隐藏 / 时间 / 演员栏展开 |
| 数据 | `Nara.MusicBackground`、`Nara.SharedRandomFanart.LockedPath`、`library_art_folder`、`favorites_art_folder` | 字符串型；`LockedPath` 表示"用户手动锁定的背景"；收藏夹封面目录下分 `horizontal/` / `vertical/` |
| 一次性标记 | `NaraHomeMenuDefaultsMusicTVOff` | `onload` 里判断后立刻 SetBool，避免重复初始化 |

**写入内置函数有 11 个，判断"有没有写入入口"时必须搜全**：
`Skin.SetBool` / `SetString` / `SetNumeric` / `SetPath` / `SetAddon` / `SetImage` /
`SetFile` / `SetColor` / `ToggleSetting` / `Reset`，以及
**`Skin.SelectBool(header, 标签|设置名, …)`**——单选互斥，选中项置真、同组其余全部置假。

`SelectBool` 最容易漏：设置名藏在 `数字|设置名` 的配对里，按 `Skin.Set` 前缀搜不到。
**2026-10-26 就因此把 15 个设置误判成"只读"**，实际它们全都有入口：

| 设置 | 写入点 | 内置函数 |
|---|---|---|
| `circle_rating` / `circle_userrating` | `SkinSettings.xml:59` | `SelectBool` |
| `movieset_onclick_*` | `SkinSettings.xml:138` | `SelectBool` |
| `tvshow_onclick_*` | `SkinSettings.xml:168` | `SelectBool` |
| `album_onclick_*` | `SkinSettings.xml:198` | `SelectBool` |
| `OriginalTitleFormat_*` | `SkinSettings.xml:68` | `SelectBool` |
| `OSDAutoCloseTime` | `SkinSettings.xml:250` | `SetNumeric` |
| `MusicOSDAutoClose` | `SkinSettings.xml:363` | `ToggleSetting` |
| `MusicOSDAutoCloseTime` | `SkinSettings.xml:372` | `SetNumeric` |
| `favorites_art_folder` | `SkinSettings.xml:228` | `SetPath` |
| `home_movies_unwatched_widget` | `Includes_SettingsDialog.xml:339` | `ToggleSetting` |
| `home_tvshows_unwatched_widget` | `Includes_SettingsDialog.xml:414` | `ToggleSetting` |
| `library_art_folder` | `SkinSettings.xml:41` | `SetPath` |
| `LyricScript_Path` | `Includes_SettingsDialog.xml:242` | `SetAddon` |
| `rating_src_auto` / `rating_src_tmdb` / `rating_src_imdb` / `douban_rating` | `SkinSettings.xml:243`（媒体页 707，主评分来源四档） | `SelectBool` |
| `hide_sec_douban`（反向开关） | `SkinSettings.xml`（媒体页 715，显示豆瓣评分） | `ToggleSetting` |
| `helper_search_off` | `SkinSettings.xml:331`（媒体页 714，反向开关） | `ToggleSetting` |
| `glass_page_op_1..6` / `glass_float_op_1..6` / `glass_play_op_1..6` | `SkinSettings.xml:711/712/713` | `SelectBool` |

首页「媒体库」卡片的封面顺序（`Includes_Home.xml` → `HomeMediaLibraryArtwork`）：

1. 自定义目录 `library_art_folder`（png/jpg）
2. Mistuary Helper 同步的 `addon_data/script.mistuary.helper/library_icons/<库名>.png`
   —— Helper 为每个库都写文件，缺封面时写 1×1 透明占位，所以这层不会 404
3. `special://skin/extras/artwork/library-default.jpg` + 库名文字

E4K 不导出库封面（没有 `library_icons` 或 `libraryart` 目录），别再引用
`plugin.service.emby-next-gen/libraryart/`。

入口都在可达 UI：设置中心（`skinsettings`）4 个侧边栏页面，歌词插件在设置对话框。

**主评分来源四档互斥**（`NaraOnlineRatingsRow`，2026-11-05）：
TMDb / IMDb / 豆瓣 / 自动。手选时读对应类型，读不到才退回 `ListItem.Rating`
（官方 E4K 只有 `default`）；TMDb 档兼容本地电影的 `themoviedb`。自动档比对
`Rating(tmdb/themoviedb/trakt/imdb/douban)`，全部不匹配用中性图标。
次评分只剩豆瓣：设置 715 是开关（默认开）。豆瓣优先读 `Rating(douban)`
（详情页；首页 / 列表仅当该类型是默认分时可读）；读不到时仅详情页回退 helper 窗口属性；
关闭或主评分已选豆瓣时整颗隐藏；烂番茄不再显示。

**Kodi 22 评分读取限制（2026-11-13 实测 22.0-RC12）**：库列表 / 卡片里的 ListItem 只带
默认评分，非默认类型（`Rating(douban)` / `Rating(imdb)` 等）在列表 / 卡片上恒空；
详情页（视频信息窗口）同样只带默认评分，非默认类型只有它是默认评分时才可读。
视频卡片评分因此只读 `ListItem.Rating`，墙上不显示第二颗评分；详情页的豆瓣第二颗靠助手
联网窗口属性。上游 v23 起才在库列表 / 小组件填充类型评分。

`circle_none`、`OriginalTitleFormat_Default` 是 `SelectBool` 里的"恢复默认"选项，
`rating_src_tmdb` 是"默认档位"（变量用无条件 `<value>` 兜底），
它们都不会出现在 `Skin.HasSetting(...)` 里，因此分别列入 `audit_skin.py` 的
`RESET_ONLY_SETTINGS` 与 `DEFAULT_ONLY_SETTINGS` 白名单。

现状（`python tools/audit_skin.py` 输出）：**94 读 / 97 写，有读无写 0、有写无读 0**。

### helper 契约（`script.mistuary.helper`）

- **硬依赖**：2026-11-05 起 `addon.xml` 声明 `<import addon="script.mistuary.helper" version="0.0.0"/>`，
  未安装 / 被禁用时皮肤**不加载**。运行时分支仍保留 `System.AddonIsEnabled(...)` 判断，
  防止插件在会话中被禁用后控件失效。
- 搜索的前置条件：`System.AddonIsEnabled(script.mistuary.helper)` **且**
  `System.AddonIsEnabled(plugin.service.emby-next-gen)`（表达式 `helper_search_ready`）。
- **搜索**：容器内容切到
  `plugin://script.mistuary.helper/?mode=search&type=movies|shows&query=<原始词>`
  （`query` 必须是最后一个参数）；开关 714 写 `helper_search_off`（反向，默认开），
  插件或 Emby 不可用时整行隐藏，容器回退本地 XSP。
- **豆瓣兜底补分**：`Rating(douban)` 为空时，详情页 `onload` 与 helper 的 `rating_monitor`
  后台线程都可调 `action=rating`；皮肤只读
  `Window(home).Property(Mistuary.Rating.Douban / .Votes / .Status / .FetchedAt / .DBID)`，
  `Status != ok` 时隐藏胶囊；首页 / 媒体库还要求 `DBID` 与 `Container(...).ListItem.DBID` 一致，防串分。
- **联网取豆瓣 720**：`RunScript(script.mistuary.helper,action=toggle_setting,key=douban_enabled)`
  （`SkinSettings.xml:261`），皮肤读 `Mistuary.Helper.DoubanEnabled`。关闭后 helper 的
  `lib/douban.py` 直接返回、不写 `Mistuary.Rating.*`（详情页与后台补分 alike）；库里已有的
  `Rating(douban)` 不受影响。715 关闭或主评分选豆瓣时，该行隐藏（`!hide_sec_douban + !douban_rating`）。
- **HDR Vivid 技术标识**：详情页 onload 调 `RunScript(script.mistuary.helper,action=techflags,type=...,dbid=...,episode_dbid=...)`，皮肤读 `Mistuary.TechFlags.*` 并用 DBID 校验；helper 为 `hdrvivid` 时抑制 Kodi 记的 `hdr10`，只显示 HDR VIVID；播放中由 service 写 `Playing.*`，OSD 优先读 `Playing.HdrLabel`。需助手 **0.6.8+**，旧版属性为空时降级为原样。
- 权威契约在插件仓库 `docs/contract.md`；改调用方式先改那边。

---

## 三、跨窗口共享的控件 ID

Kodi 的 `SetFocus(id)` / `onleft/onright` 都按数字 ID 找控件，改名或删控件会静默失效。

| ID | 用途 | 备注 |
|---|---|---|
| `9000` | 首页顶部导航 grouplist | 几乎所有 `onback`/`onup` 的归宿 |
| `9011`/`9012` | 首页初始焦点（有/无"电影"按钮两种） | `onload` 里按 `HomeMenuNoMovieButton` 二选一 |
| `9017` | 文件区的"返回"按钮 | 与 `Home.FileReturnControl` 一起用 |
| `15010` | 首页文件源卡片 panel | 内容 `sources://files/`，`target="filemanager"` |
| `50`/`51`/`501` | 列表/海报视图容器 | 技术标识行用 `Container(50).ListItem` 之类的前缀 |
| `5100`…`6800` | 首页各小组件容器 | `HomeVideoHeroDetails` 通过 `list_id` 参数拿到 |
| `16090` | 搜索结果的共享 fanart 容器 | `onunload` 里读它的 `Art(fanart)` |
| `16997` | 搜索页「输入」按钮（图标形态） | 点 `SendClick(16999)` 打开系统键盘，手机 App 才有文本注入落点 |
| `16998` | 搜索输入框（可见按钮） | 点击 `SetFocus(16992)` 回自绘键盘；`onright` 指向 `16997` |
| `16999` | 隐藏 edit（1×1，屏幕外） | **所有搜索路径的唯一 query 来源**：`Control.GetLabel(16999).index(1)` |
| `804` | 顶部导航的"文件"按钮 | `onfocus` 写 `Home.Section=files` |

**搜索输入的三件套**（`xml/Includes_Search.xml` 的 `NaraSearchKeyboard`）：

- 文本唯一来源是隐藏 `edit 16999` 的 `label.index(1)`，`NaraSearchMoviesPathVar` / `NaraSearchTVShowsPathVar` 都读它，所以任何新输入方式都必须最终落到这个控件上。
- 自绘 T9 键盘走「`SetFocus(16999)` → 发 `Number2`–`Number9` → 立刻 `SetFocus(16992)`」，焦点从不停在 edit 上。
- 「输入」按钮（`16997`）走「`SetFocus(16999)` → `Action(Select)`」，让 Kodi 弹出 `DialogKeyboard.xml`。**这是手机遥控 App 唯一的落点**：`Input.SendText` 的官方语义是「关闭一个已打开的输入对话框」，不会直接写进普通 `CGUIEditControl`；键盘没弹出时 Kodi 会**丢弃**文本（Kodi 论坛实证）。
- **别用 `SendClick(16999)`**（2026-11-13 踩过）：它发的是 `GUI_MSG_CLICKED`，而 `CGUIButtonControl::OnMessage` 只处理 LABEL 类消息，不会转成 `OnClick()`，按了完全没反应（Kodi 22 源码 `GUIButtonControl.cpp` 确认）。能走通的是 `OnAction` 里的 `ACTION_SELECT_ITEM → OnClick()`。
- 「输入」按钮的形态是**图标不是文字**（2026-11-14）：`16997` 自身 `label` 留空，只负责焦点与点击；图标由紧跟其后的两个 `image` 画（`icons/keyboard/keyboard.png`，48×30 LA，`left=940/top=17` 即 88×64 按钮的正中位），常态 `text_secondary`、`Control.HasFocus(16997)` 时叠一层 `text_primary`。图标尺寸按实机观感定（原「输入」两字亮像素 45×22；图标 48×30，比例 1.6:1，接近 `letters.png` 的 56×36），换文字时别再动 `16997` 的宽高。**不要用 `$LOCALIZE` 加回文字**：`#31831` 已随图标撤掉，单测会拦未引用串。
- 2026-11-13 实机（Kodi 22.0-RC2）：`SetFocus(16999)` + `Action(Select)` 弹出 `DialogKeyboard.xml`（QWERTY + 空格 + 确定/取消）；`Input.SendText` 注入「诺兰」后文本写回 16999，约 4–7 秒后容器出现结果，整条链路成立。注意 `Input.SendText` 是**追加**不是替换，`done=true` 也不保证关闭对话框。
- **键盘弹窗在搜索页不画自己的背景**（2026-11-14）：`DialogKeyboard.xml` 的 `NaraDialogFanartBase` / `NaraDialogScrim` / 底部 `osdfade` 三层在「Home 分区 = search 且 `Window.IsActive(virtualkeyboard)`」时整层让位（表达式 `nara_keyboard_search_backdrop` / `nara_dialog_fanart_visible`，定义在 `Includes.xml`），直接透出 Home 的搜索背景栈。原因有两条：① 弹窗自己的三层叠下来只剩约 5% 亮度（剧照 ×`fanart_dim_*` → `sc_*` 遮蔽 → `osdfade` 屏幕范围 80–97% 黑），与 T9 键盘背后完全不是一档；② 弹窗只认 `Home.SharedRandomFanart(.SessionPath)`，拿不到搜索页当前聚焦条目的结果剧照，图也可能不是同一张。改这层时**别把 `Window.IsActive(virtualkeyboard)` 去掉**，否则所有弹窗在搜索页打开都会误让位。玻璃面板（`gl_*`）保留，键盘按钮的可读性靠它。
- **搜索页弹出的系统键盘上方不留导航条**（2026-11-14）：弹窗是模态的，Home 的导航条（底板 + `grouplist 9000`）在「搜索分区 + `Window.IsActive(virtualkeyboard)`」时整条让位（同一个表达式 `nara_keyboard_search_backdrop`），既点不到、也不会和弹窗标题「输入数值」挤在同一条带子里。底板和 grouplist 各自写 `!$EXP[nara_keyboard_search_backdrop]`（2026-11-18 底板仍是 32 条生成块，两处共用同一条件，改一处要同步另一处）。左上角汉堡按钮（804）和右上角时钟不在这条链里，保持原样。
- **虚键盘的窗口名是 `virtualkeyboard`**（2026-11-14 实机踩过）：`dialogkeyboard` 会让 log 刷 `Window Translator: Can't find window`，条件恒假、背景照旧压暗；`keyboard` 同样解析不到目标窗口（不报错但不成立）。只有 `virtualkeyboard` 指向 10103。这条路没法用单测兜住，验完必须看 kodi.log 里有没有 `Window Translator` 报错。
- **键盘标题固定是「输入数值」**：`CGUIEditControl` 把 `m_inputHeading` 初始化为内置串 16028（"Enter value"），`GUIControlFactory` 只解析 `password`，没有 `heading` / `inputtype` 标签，皮肤 XML 改不了。要自定义标题只能走插件的 `xbmcgui.Dialog().input(heading=...)`。

**已删除的 ID**：`15020`（常用文件夹 8 槽位 panel，2026-10-26 移除，因为没有写入入口）。
如果以后要恢复，`git log -S"HomeFileShortcutItems"` 能找到原实现。

---

## 四、改这些地方时要注意

1. **对话框里的开关**用 `Skin.ToggleSetting` / `Skin.HasSetting`，不要用 `SetProperty`——
   非模态对话框的 `SetProperty` 会落到别处，读端永远 false（踩过两次）。
2. **grouplist 里的 button 必须自己写 `onleft`/`onright`**，并且指向目标按钮的 id；
   包装用的 `<control type="group">` 没有 id，Kodi 串不出导航链。
3. **`<include>` 有 `<param>` 就必须有 `<definition>`**，否则整条 include 被丢弃（`ChannelManagerList` 就是这么坏的）。
   参数本身不声明也能用，调用点传的值会和默认值合并。
4. **技术标识胶囊现在有四条渲染路径**：图标 / 文字 × Kodi 22 / 21。
   入口统一在 `NaraTechnicalFlag`，不要在内容段直接调 `NaraTechnicalTextPill`——
   那样会绕过图标分支。细节见下一节。
5. **皮肤字符串 31000–31999 是自有区间**，`$LOCALIZE[31xxx]` 必须在 `language/*/strings.po` 里；
   31xxx 以下都是 Kodi 内置串，`audit_skin.py` 不会再报缺失。
6. **插件列表的状态列用 `ListItem.Property(Addon.Status)`，不要用 `ListItem.AddonLifecycleType`**。
   后者是"生命周期"（normal / deprecated / broken），跟启用状态无关——健康插件永远 normal，
   所以插件被禁用后仍显示"正常"。`Addon.Status` 由 Kodi 在 `AddonsDirectory.cpp` 里按
   **已禁用 > 有更新 > 已损坏 > 已弃用 > 已启用** 的优先级算好，是本地化文案，直接显示即可。
   渲染入口统一在 `$VAR[NaraAddonListStatusVar]`（`Variables.xml`），
   已禁用/已损坏 = `status_error`，有更新/已弃用 = `status_warning`，已启用 = 标签自身颜色。

### 4.1 技术标识图标（techflags）

| 项 | 约定 |
|---|---|
| 入口 | `NaraTechnicalFlag` → `NaraTechnicalIconPill`（**只有图标一条路径**，见 4.1.1） |
| 图标路径 | `techflags/color/<类别>/<原始值>.png`，由 `NaraTechnical*IconMap` 查表 |
| 生成脚本 | `tools/gen_techflag_icons.py`（`--check` 供 CI） |
| 素材规格 | 96×56 画布（约 2:1），显示框 48×28；胶囊 72（DV 带档位 100），itemgap 8 |
| 评分胶囊 | `NaraOnlineRatingItem` 同款底板：114（IMDb 128），内边距 12 |
| 开关 | `hide_techflag_icons`，关掉 = **整行不显示技术标识**（2026-10-31 起不再是"换成文字"） |
| HDR 槽位 | 只出两颗：主 HDR（优先 `HdrType`，没有才用 `HdrType.1`）+ 第二种不同的 HDR |
| 位置 | 四处（详情页 / 首页 / 搜索 / 海报视图 51）**全部并入评分行**：`NaraOnlineRatingsRow` + `inline_flags=true`；已无独立行组件 |

**三条硬约束**：

1. **每个取值都必须有图标。** `IconMap` 覆盖 TextMap 的全部 key；素材库没有 logo 的
   冷门格式由脚本用显示名渲染成白字标。所以运行时不判断"这个值有没有图"——
   `$MAP` 只出现在 `<texture>` 里，和原有用法一致。**不要把 `$MAP` 写进 `<visible>`**：
   现有代码里没有先例，行为未经验证。
2. **加新取值要改两处**：`*TextMap`（显示名）+ 重跑生成脚本（补图标）。只改前者的话，
   Kodi 22 上会因为 IconMap 缺 entry 而显示空图。
3. **声道不用图标，只出文字。** 素材按声道数命名且图上印死了布局文字，而
   `5.1.2`/`7.1` 同为 8 声道、`5.1.4`/`7.1.2` 同为 10 声道，图必然说谎。
   `skin.estuary.nara` 的「Atmos 码 + 声道数」推断在本机片库不成立（DB 里没有 `*_atmos`）。

---

### 4.1.1 Kodi 条件求值：三个已经踩过的坑（2026-10-31）

**Kodi 的条件一旦求值失败，一律按 `true` 处理。** 所有"互补二选一"的写法在这种前提下都会同时成立。

| 写法 | 实测症状 | 正确做法 |
|---|---|---|
| `String.IsEqual($PARAM[hdr_detail],5)` —— 裸数字 | 4 个按档位互斥的变体全部命中，一格画出 4 颗 DV 胶囊 | 数字也当字符串，加引号：`&quot;5&quot;` |
| `<include content="X" condition="…$PARAM[y]…">` | `$PARAM` 在解析 include 时**不替换** → 条件恒 false（或恒 true）：整段 XML 消失，或该消失的还在 | 用外层 `<control type="group">` 的 `<visible>` 分流；`<visible>` 里的 `$PARAM` 是正常替换的 |
| 条件里引用一个值是 `$MAP[...]` 的参数（如 `String.IsEmpty($PARAM[icon])`） | `$MAP` 在条件里不展开，字面量里的 `[` 让整条条件解析失败 → 两条分支一起 false，整排标识消失 | 不要在条件里引用 `$MAP` 参数；判"有没有图标"要换数据源 |

**由此定下的结构**：技术标识只有一条渲染路径（图标胶囊），"图标 / 文字"不再靠条件切换；
`NaraTechnicalTextPill` 只剩声道那一颗直接调用。`$EXP[...]` 也别再用来做互斥判据
（`String.StartsWith(System.BuildVersion,21)` 在 22.0-RC1 上同样失效）。

---

### 4.2 Emby 节点 vs Kodi 库：首页各行读的是什么（2026-10-30 实测）

首页各行读的节点分两类，名字表现完全不同：

| 行 | `content_path` | 数据源 | 名字 |
|---|---|---|---|
| 电影「媒体库」 | helper `mode=libraries&type=movies&source=auto\|emby\|local` | 自动/Emby：`library/video/emby_movies_*/index.xml`（E4K 库节点）；本地：`sources.xml`；未装 helper 才回退 `videodb://movies/tags/` | ✅ 干净（华语电影…） |
| 电视剧「媒体库」 | helper `mode=libraries&type=tvshows&source=auto\|emby\|local` | 同上（`emby_tvshows_*` / 本地源） | ✅ 干净 |
| 音乐「类别」 | `library://music/` | **Emby 动态节点** | ❌ `EMBY DYNAMIC: xxx (music)` |
| 电影/电视剧「类别」 | `library://movies/` 等 | 动态节点 | ❌ 同上（默认被 `home_no_*_categories_widget` 关掉） |

> **2026-12-25 变更（定稿）**：电影/电视剧「媒体库」不再读 `tag` 节点。原设计靠 Emby Next Gen 把库名写成
> Kodi tag，但 tag 表是共用的——Kodi 的 TMDb 刮削器会把 TMDb keywords 写成 tags（电影 `add_tags`、
> 剧集 `keywordsastags`，默认都开），Emby 同步的 NFO `<tag>` 也进同一张表；而且「自动」档只看 E4K
> 插件是否启用，E4K 装了但库是本地刮削时也会误读 tags 节点，列出一堆关键词。
> 现在由 helper 统一提供，**同一时刻只出一支（不并存）**：`Home.xml` 两页各 1 个 `HomeMediaLibraryRail`
> （`content_path=plugin://script.mistuary.helper/?mode=libraries&type=...`，`item_limit=0`，
> `background_art_condition=ListItem.Property(library.art)`），来源由 helper 读皮肤设置
> `addon_data/skin.mistuary/settings.xml` 的 `nara_libsrc_emby/local` 决定（都没设=自动）；helper 是
> `addon.xml` 硬依赖，不再保留 tags 兜底分支。helper 内部：
> - Emby 档：读 `library/video/emby_{movies,tvshows}_<库名>/` 的 `all.xml`（干净名字 + 真实 tag 名）与
>   `index.xml`（icon、`embyvieworder`），`VideoLibrary.GetTags` 建 label→tagid 并过滤空库，点击
>   `videodb://{movies,tvshows}/titles/?tagid=<id>`（JSON-RPC 不可用时回退 `library://video/<目录名>/all.xml`）；
> - 本地档：`sources.xml` 读全部 `<path>` 与 `<thumbnail>`、过滤 E4K 注入源与 `plugin://`；每个源×类型用
>   `path startswith` 调 `VideoLibrary.GetMovies/GetTVShows`（剧集加 `numepisodes>0`）确认有内容才出卡，点击
>   `videodb://{movies,tvshows}/titles/?xsp=<JSON>` 进原生库视图；
> - 自动档：有 Emby 库节点走 Emby，否则本地。
> 卡片设 `ListItem.Property(library.source)`（emby/local）与 `library.art`；`HomeMediaLibraryArtwork` 的
> `library_icons/<库名>.png` 层只在 `source=emby + Art(thumb) 为空` 时显示；`Includes_HomeVideo.xml`
> 两个可见性表达式只判 helper 启用。未采纳「全部（Emby+本地并存）」方案（用户决定不并存）。
> 相关代码：`script.mistuary.helper/lib/media_libraries.py`。

**根因**：Emby Next Gen 把媒体库名写成 **Kodi 的 tag**——`MyVideos149.db` 的 `tag` 表实测 14 行
（华语电影 / 外语电影 / 动画电影 / 国产剧 / Movies (Favorites)…），`tag_link` 1254 行。
但 **Kodi 音乐库没有 tag 表**：`MyMusic84.db` 20 张表全查过，只有
`album` / `artist` / `song` / `genre` / `art` / `source` 这些，**没有「媒体库分类」这个概念**。
所以音乐拿不到干净库名，只能退回动态节点。

**三条传递方式**：

1. **Kodi 库同步**（`videodb://` / `musicdb://`）—— 条目写进数据库，最干净
2. **动态节点**（`plugin://plugin.video.emby-next-gen/`）—— 实时查服务器，名字带 `EMBY:` 前缀
3. **XSP 智能播放列表** —— 自定义规则，干净

**皮肤层无法过滤列表项**。这两种写法**验证过都不行，别再试**：

| 写法 | 实测结果 |
|---|---|
| `$INFO[String.Replace(ListItem.Label,EMBY DYNAMIC: ,)]` | 显示成 `EMBY DYNAMIC:`，库名整个丢掉 |
| `$INFO[String.Replace($ESCINFO[ListItem.Label],EMBY DYNAMIC: ,)]` | 同样不成立 |

原因：`$INFO[...]` 按逗号切参数，`String.Replace(a,b,c)` 的三段被当成 `info` / `prefix` / `suffix`，
info 求值失败变空，只剩 prefix 显示出来。**Kodi 的字符串函数不能在 `<label>` 里这样用。**

**真要改的话只有两条路**：

- **Emby 服务器端**关掉动态节点（若有此选项，属 Emby 配置，不在皮肤层）
- 把 `content_path` 换成 `musicdb://genres/`——实测 `genre` 表有 7 个干净流派：
  国语流行 / 粤语流行 / 中国摇滚 / 台湾流行音乐 / 摇滚 / 原声音乐 / 国际流行。
  代价是语义从「媒体库列表」变成「流派列表」

> **2026-10-30 决定：不改。** 保留 `library://music/`，接受前缀。理由是「类别」行的语义
> 就是媒体库列表，换成流派属于改功能而不是修 bug。

---

### 4.3 首页剧集行的技术标识：两级隐藏探针（2026-10-31）

剧集（show 层级）没有文件级流信息，`ListItem.VideoResolution` 恒为空。首页 hero 的做法和详情页
`5100`（季）→ `5101`（集）同构，但首页没有分集货架，所以自己造两级 1×1 隐藏列表：

| 控件 | id | content |
|---|---|---|
| `HomeHeroSeasonProbe` | `season_id`（如 `620095`） | `videodb://tvshows/titles/<DBID>/` + `sortby=season ascending limit=1` |
| `HomeHeroEpisodeProbe` | `episode_id`（如 `620096`） | `$INFO[Container(<season_id>).ListItem.FolderPath]` + `sortby=episode ascending limit=1` |

- **id 必须由 `Home.xml` 逐处传字面量**（电影 6 个英雄区 + 剧集 5 个，每个一对）。
  不要写 `$PARAM[list_id]95` 这种拼接——动态拼出来的容器 id 进条件/内容路径必翻车。
- 两个探针**总是生成**，加载与否交给各自的 `<visible>`（季探针判 `DBType=tvshow + DBID>0`，
  集探针判季列表 `NumItems>0`）。不可见的容器不取数据，电影分区零开销。
- 评分行按 `DBType` 拆两条，用 **group 的 `<visible>`** 分流；电影那条的参数与详情页逐字相同，
  剧集那条多传 `technical_episode_prefix = Container(<episode_id>).ListItemAbsolute(0)`。
- **已知数据限制**：库里没有 streamdetails 的剧集（本机 517 部里 7 部）不会出标识；
  第一季是 S00 特辑的（9 部）会先拿到特辑。

---

## 五、设置页内容区标准（2026-10-27 统一）

设置中心下的所有页面共用一套几何。**注意区分「内容矩形」和「视觉文字边界」**——
这是踩过的坑：只看矩形会把文字摆得比 PVR 靠左 28px。

| 元素 | 坐标 | 说明 |
|---|---|---|
| 玻璃面板 | `left 505 / top 145`，`1355 × 740` | |
| **内容矩形** | **`left 525 / top 193`，`1315 × 整行倍数`** | 焦点范围、滚动条用这个；高度见 §5.0 |
| **视觉文字/卡片边界** | **`left 553 / right 1812`，`top 193 / bottom 837`** | 宽 `1259`，是**内边距基准**，列表不得越过 |
| 滚动条 | `left 1874 / top 193`，`8 × 与列表同高` | 在面板外侧，**轨道要和列表同高**，否则滑块比例算错 |
| 左侧栏 | `left 76 / top 165`，`368 × 685` | |
| 底部帮助条 | `left 545 / top 915`，`1255 × 100` | |

**四边内边距都是 48**：左 `553−505`、右 `1860−1812`、上 `193−145`、下 `885−837`。
用 `bottom` 写是 `1080 − 837 = 243`。

### 5.0 列表高度必须是「整行」的整数倍（2026-11-13 定）

**设置页最容易犯的错，用户一眼就能看出来。**

Kodi 的 `grouplist` / `fixedlist` 对超出容器高度的行是**硬切断**（不是隐藏，是裁一半），
底部露出半截文字。所以容器高度必须正好装下整数行：

```
n 行占  n × 行高 + (n−1) × itemgap
判据     (height + gap) % (row + gap) == 0
```

| 页面 | 行高 | itemgap | 高度 | 行数 |
|---|---|---|---|---|
| `SettingsCategory.xml` | 76 | 2 | **622** | 8 |
| `SettingsProfile.xml`（`grouplist id=9001`） | 76 | 2 | **622** | 8 |
| `EventLog.xml`（`fixedlist id=50`） | 76 | 0 | **608** | 8 |
| `SettingsSystemInfo.xml` | — | — | 644 | 纯 label，没有「行」的概念 |
| OSD 设置（`Includes_SettingsOSD.xml`） | 70 | 0 | **700** | 10 |
| 插件设置（`NaraSettingsDialogLayout` / `DialogAddonSettings`） | 72 | 2 | **590** | 8 |

**644 这个旧数字是万恶之源**：它无法被任何整数行高整除（76+2 时 = 78×8.25），
所以「四页都用 644」的旧契约必然切半截。位置（525 / 193 / 1315）仍然跨页一致，
**只有高度各页按自己的行高算**。

⚠️ **`image id="11"`（组间分隔模板）必须删掉**（2026-11-13）：
Kodi 会在每个分组之间克隆它、渲染成**一整行空白**。它是个死结——
- 设 76 → 组间多一整行（用户报「组与组距离太大」，实测 153px vs 正常 78px）
- 设 22 → 每组断点漂移 6px，累积后重新切半截
- 设 0 → 仍占一个 itemgap（2px），多组累积同样漂移

删掉模板后 `AddSeparator` 是 `GetControl(11)` 判空后跳过，不占高度也不占行距；
组间只剩 `label id=14`，间距与行距完全一致且严格对齐。

⚠️ **`label id="14"`（分组标题）高度必须等于行高**（76 / 72 / 70）。
写成 60、56、75 这类值会让断点随内容漂移，同样切半截。
若某个页面要保留 `image id="11"`，高度也必须等于行高。

回归测试：`tools/test_skin_settings.py` 的 `_assert_whole_rows()`。

> `SettingsProfile` 的卡片容器要写 `top 188`（不是 193）——它的 itemlayout 里
> 卡片本身有 `<top>5</top>`，`188 + 5 = 193` 才对齐。其它页面没有这个偏移，直接写 193。

**为什么是 28**：PVR 那页的设置行用 `<include>NaraSettingsRow</include>`，
它自带 `<textoffsetx>28</textoffsetx>`，所以容器从 525 起、**文字实际从 553 起**。

**判断规则：容器里有没有 `NaraSettingsRow`**

| 容器内容 | 容器 left / width | 文字落点 |
|---|---|---|
| **有** `NaraSettingsRow`（设置行） | **525 / 1315** | 525 + 28 = **553** |
| **没有**（卡片、纯 label、进度条） | **553 / 1259** | **553** |

⚠️ **28 只能加一次**。容器放到 553、里面又是 `NaraSettingsRow`，文字会跑到 581，
比 PVR 右 28px（2026-10-27 踩过，用户拿 PVR 截图对比才发现）。

⚠️ **28 只补水平方向，纵向 top 一律 193，height 按 §5.0 的整行倍数算**。2026-10-28 修 `SettingsProfile` 时发现
`grouplist id=9001` 被写成了 `top 161 / h 708` —— 明显是把 `189/652` 连 top 一起减 28、
height 又加 56 的结果。那两行设置比 PVR 页高 32px，用户一眼看出"四周空隙没对齐"。
**横向用 `NaraSettingsRow` 就减 28，纵向永远不跟着动。**

各页实际取值：

| 页面 | 做法 |
|---|---|
| `SettingsCategory.xml`（播放器/媒体/界面/网络/系统/PVR） | 容器 525 / 1315 / **h 622**；行和标题都带 textoffsetx=28 → 553 |
| `SettingsProfile.xml` | **两个容器分开**：设置行 `grouplist id=9001` → **525 / 1315 / top 193 / h 622**（76+2 × 8）；卡片 `panel id=2` → **553 / 1259 / top 188 / h 649**（卡片 itemlayout 自带 `top=5`，188+5=193 才对齐；高度别小于 660 的那套算法——现在卡片缩到 90% 后 2 行只要 594，够用） |
| `SettingsSystemInfo.xml` | 纯 label / textbox，没有行 include → **553 / 1259 / h 644** |
| `EventLog.xml` | 列表矩形 **525 / 1315 / top 193 / h 608**（76 × 8，无 itemgap），行内第一个控件 `left=28` → 视觉落在 553 |

- 内容矩形右下角 = `1840, 837`；用 `bottom` 写是 `1080 − 837 = 243`。
- 纵向也统一成 48：原来上下只有 16，2026-10-27 按用户要求改成 48。
- **不要拿 `AddonBrowser.xml`（插件管理）当基准**：面板 `1355 × 830`，
  左侧栏下半区被插件详情占用，和设置页不是一套版式。
- 帮助条分工：
  | 页面 | 控件 | 内容 |
  |---|---|---|
  | SettingsCategory | `textbox id=6` | Kodi 设置窗口自动填当前项说明 |
  | SettingsProfile | `textbox id=6` + `$VAR[NaraSettingsProfileHelpVar]` | **id=6 在这一页不会被自动填（实测空白）**，必须自己绑；按焦点切 31734/31735 |
  | EventLog | `label id=70` + `textbox id=71` | 标题 = `ListItem.Label`，正文 = `Property(Event.Description)` |
  | SettingsSystemInfo | 无 | 没有"当前项"，底部 y 555–885 已被内存/CPU 浮层占用 |

其它踩过的坑：`SettingsSystemInfo` 的 grouplist 曾只有 370 高，装不下 12 行（合计 564），
最后 4 行被截断；`textbox id=30` 与 `group id=102` 的 `bottom` 曾是 545/80，
内容溢出到 y=1000（超出面板 115px）。都已修正。

## 六、弹窗表头标准（2026-11-05 统一）

完整表格见 `docs/HANDOVER.md` §5.16。这里只记**不能违反的两条**：

1. **标题左边距用 `header_left` 逐弹窗传**，不要写死一个值。各弹窗正文起点从 10 到 48 不等：
   OK 弹窗 48、选择列表 **40**（不是 20 —— 要对齐的是行内文字，不是高亮块）、媒体源 32、
   数字输入 44、视频管理 / 播放控制 20、PVR 全屏页 32。
2. **改 `DialogBackgroundCommons` 一次影响 16 个窗口**。改完至少开两个不同尺寸的弹窗验收：
   915×400 的 OK 弹窗 + 1220×750 的选择列表。

标题字号 `font28_title`、top 24、右上 vendor 图标 32px @ `right 60 / top 36`。
另外三套表头（`NaraSettingsDialogFrame` / `NaraStreamDialog*` / `DialogAddonInfo`）数值不同，别混着改。

## 七、发版日志（changelog.txt）风格（2026-11-08 定）

- **Kodi 风格：专业术语、简练**。面向用户只写「行为有什么变化」，一条一事；
  按 `[新增]` / `[调整]` / `[修复]` / `[依赖]` / `[移除]` 分节。
- **只写最终形态**：开发过程中反复修改、中间方案、试错历程一律不写，直接写最后那次的结果。
- 不写开发内部内容：根因分析、与其他皮肤 / 插件的对照、实测数据、单测数量、校验清单——
  这些属于提交说明或 `docs/`，不进 changelog。
- 参照范例：本仓库 `2.2.1` 段；helper 侧参照 `script.mistuary.helper` 的 `0.5.0` 段
  （行文规范详见其 `docs/release.md` §1.1）。

---

---

# 附：环境、验证与素材规格（原 docs/HANDOVER.md 合并而来）

## 2. 环境与路径

| 项 | 值 |
|---|---|
| 源码 | `<仓库根>`（分支 `universal`，与 `origin/main` 同源） |
| 实机皮肤目录 | `%APPDATA%\Kodi\addons\skin.mistuary` |
| 实机 Kodi | **22.0-RC1**（build version code `21.90.901`，build 20260927） |
| 日志 | `%APPDATA%\Kodi\kodi.log` |
| Python（带 Pillow） | `<python>` |
| 贴图打包 | `python tools/xbt_tool.py pack`（662 张 → 7.6 MB） |

> 实机 Kodi 会随用户升级而变（BETA2 → RC1 就是一次）。看版本别看本文档，
> 看 `kodi.log` 首行：`Starting Kodi (22.0-RC1 (21.90.901) Git:...)`。

**部署命令**（改完代码必须同步，用户靠这个实机验证）：

```powershell
$src = "<仓库根>"
$dst = "%APPDATA%\Kodi\addons\skin.mistuary"
robocopy $src $dst /MIR /XD .git .workbuddy-ai __pycache__ /XF *.pyc .gitignore /NJH /NJS /NDL /NP /NFL
```

- 退出码 0–7 都算成功；`/MIR` 会删掉目标端多余文件（包括本地的 `build/`）。
- **不要写成 .ps1/.bat 脚本文件**（源码路径含中文，脚本编码会出问题），直接执行命令。
- 贴图改过要重新 `pack` 并重启 Kodi；只改 XML 也要重启（皮肤在启动时加载）。

---
## 5. 验证（现在就能跑）

```bash
cd /d "<仓库根>"
set PY="<python>"

%PY% -m unittest discover -s tools -p "test_*.py"     # 期望 91 项全绿
%PY% tools/audit_skin.py --strict                      # 期望 EXIT=0
%PY% tools/gen_techflag_vars.py --check                # 期望"与 map 同步"
%PY% tools/xbt_tool.py unpack media/Textures.xbt -o %TEMP%\xbt_check   # 期望 739/739
```

实机检查（重启 Kodi 后）：

```bash
grep -c "LoadTTF: Couldn't load" %APPDATA%\Kodi\kodi.log        # 期望 0（改之前 3525）
grep -c "invalid include definition" %APPDATA%\Kodi\kodi.log    # 期望 0
```

> **陷阱：同步完必须重启 Kodi，否则日志骗人。**
> 2026-10-26 那次部署（10:51）时 Kodi 从 09:59 就在跑，`kodi.log` 里一直是旧的
> 94 条字体错误 + 2 条 include 错误，看起来像"没修好"，其实只是运行时还在用旧皮肤。
> 11:35 重启后两项立刻归零。
> 判断方法：`kodi.log` 首行的 `Starting Kodi` 时间必须**晚于**部署时间。

**实测结果（2026-10-26 11:35 重启，Kodi 22.0-RC1）**：

| 检查项 | 结果 |
|---|---|
| `LoadTTF: Couldn't load` | **0**（修复前 3525） |
| `invalid include definition` | **0**（修复前 2，均为 `ChannelManagerList`） |
| 单元测试 | **58 项全绿** |
| `audit_skin.py --strict` | 退出码 **0**；缺失 include/变量/字体/贴图/字符串全 0；皮肤设置 66 读 / 68 写，有读无写 0、有写无读 0 |
| `gen_techflag_vars.py --check` | 与 map 同步 |

日志里剩余的无害噪声（不用管）：

- `special://masterprofile/Thumbnails/...` 失败 —— Emby 插件缩略图，与皮肤无关。
- `EMBY.emby.http: Websocket receive interrupted` —— 网络，与皮肤无关。

> 首页媒体库卡片以前会给缺封面的库打 `libraryart/<库名>.jpg` 加载失败日志。
> 2026-11-05 起 Helper 为每个库都写 `library_icons/<库名>.png`（缺封面写透明占位），
> 这条噪声已经归零。唯一残留是用户自配「自定义封面目录」但目录里缺图时。

1. 字体变成 Inter（中文正常、粗体正常）
2. PVR → 分组管理，左右两个频道列表都能出频道
3. 首页「文件」里点不同文件源卡片，进对应目录（配两个源测）
4. 播放中按 `O`，「显示输出」那行有值（`System.ScreenMode`）
5. 详情页技术标识：`4K UHD` / `DOLBY VISION`，**不能出现 `$MAP[` 原文**

> 1.5.2 起只支持 Kodi 22，Kodi 21 的验收项已作废（见 `HANDOVER.md` §5.2）。

---
### 6.4 已修：`<texture fallback="...">` 在官方 Kodi 上完全无效（原 69 处）

**事实**：`CGUIControlFactory::GetTexture`（`GUIControlFactory.cpp:424-455`）只解析
`border` / `infill` / `flipx` / `flipy` / `diffuse` / `colordiffuse` / `background` /
`mipmap` / `subpixel`。**没有 `fallback`**。

全仓库搜 `fallback` 只有两处是真的：
- `<label fallback="...">`（`GUIControlFactory.cpp:690`，信息标签取不到值时的兜底文字）——有效；
- `CTextureManager` 里 "check all fallbacks" 指的是**贴图搜索目录**，不是占位图。

官方 wiki 的 [Texture Attributes](https://kodi.wiki/view/Texture_Attributes) 也只列了上面那几个。

**后果**：`<texture fallback="DefaultVideo.png">$INFO[ListItem.Art(thumb)]</texture>`
在取不到图时**什么也不画**，占位图不会出现。

**现状：69 处已全部改写（2026-10-26），`audit_skin.py` 报 0 类。**
（`<texture fallback>` 是原魔改内核的扩展属性，官方版没有；`<label fallback>` 是官方属性。）

改法分三条路线，以后再加新图控件照这个来：

| 路线 | 用在哪 | 做法 |
|---|---|---|
| **A. 修变量** | 标签本身是 `$VAR[X]` 的 22 处 | 把变量末尾那条**无条件** `<value>` 改成 `condition="!String.IsEmpty(...)"`，后面补一条占位图 |
| **B. 建变量** | 标签是固定 `$INFO[...]` 的 37 处（20 种组合） | 按 (主标签, 占位图) 建 `NaraImg*` 变量，`<texture>` 改引用 `$VAR[...]` |
| **C. 改参数默认值** | 标签是 `$PARAM[...]` 的 9 处 | 把 include 的默认参数指向带兜底的变量（`NaraImgIconOrFolder` / `NaraImgIconOrTvShows` / `NaraImgArtThumbOrIcon`） |

**踩坑提醒**：
- 变量是**自上而下取第一条成立的 `<value>`**。无条件值放在中间或末尾会挡住后面的兜底，
  必须先把最后那条改成条件式再补兜底。
- 带格式参数的标签（`$INFO[ListItem.ActualIcon,flags/...,.png]`）要用**第一个参数**
  做空值判断，不能把整串塞进 `String.IsEmpty()`。
- `$PARAM[...]` 没法判断空值，所以只能在参数默认值/调用点做兜底，不要试图加垫底控件——
  这些控件的 `aspectratio` 多是 `keep`，垫底图会从四周露出来。

---

### 6.5 素材规格：媒体库卡片封面

- 皮肤不再内置任何分区封面：`libraryart/` 已删除（2026-11-05），只剩
  `extras/artwork/library-default.jpg` 这一张兜底图（640 × 360，深色干净底）。
- 真实封面由 Helper 同步到 `addon_data/script.mistuary.helper/library_icons/<库名>.png`。
  **Helper 为每个库都写文件**：Emby 没设封面时写 1×1 全透明 PNG 占位，
  透明像素露出下层的兜底图与库名 label。这样皮肤那层永远不会加载失败。
- 兜底图**必须保留**：Emby 某个库没设封面、Helper 还没同步完、Emby 离线时，
  卡片最终都落到这张图上。想换图直接覆盖同名文件。
- 用户自备封面走「设置 - 界面 - 媒体库封面文件夹」的自定义目录，png / jpg 都支持，
  文件名须与库名完全一致。这是唯一会主动尝试不存在文件的图层，缺图时会有日志。
- 原 24 张内置图的原图仍在 `.workbuddy-ai/backup/libraryart-originals/`（被 git 忽略），
  需要恢复时从那里拷回。
