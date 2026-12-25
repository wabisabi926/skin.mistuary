# -*- coding: utf-8 -*-
"""首页两行续播 / 电影·电视剧页 Hero 布局的契约。

锁 2026-11-18 最终形态：
- 导航默认落在「首页」(9018)，两行分别是电影/剧集续播；
- 电影/电视剧页隐藏续播行，媒体库行与首页剧集行同一 y（spacer 818）；
- 电影/电视剧页 Hero 下移 200，内部间距 215/282；首页 Hero 保持 202/258；
- 背景轮播源必须是带 fanart 的续播电影，不再是库 tag；
- 不再使用魔改内核的 ListItemSettled。
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
XML = ROOT / "xml"


def read(name):
    return (XML / name).read_text(encoding="utf-8")


class HomeLibrariesPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = read("Home.xml")
        cls.includes = read("Includes_Home.xml")
        cls.variables = read("Variables.xml")
        cls.settings_dialog = read("Includes_SettingsDialog.xml")

    def test_default_focus_is_home_tab(self):
        self.assertIn(
            '<onload condition="String.IsEmpty(Window(home).Property(Home.Section))">SetFocus(9018)</onload>',
            self.home,
        )
        self.assertIn('<control type="togglebutton" id="9018">', self.home)
        self.assertIn('<label>$LOCALIZE[31769]</label>', self.home)

    def test_home_continue_rows_use_kodi_native_action(self):
        """首页续播两行统一走 Helper 的 Kodi 原生动作，不再有皮肤重复设置。"""
        rails = self.home.split('<include content="HomeContinueWatchingRail">')[1:]
        for list_id in ("18010", "18012"):
            with self.subTest(list_id=list_id):
                block = next(part for part in rails
                             if '<param name="list_id" value="%s"/>' % list_id in part)
                block = block.split("</include>", 1)[0]
                self.assertIn('<param name="onclick_condition" value="true"/>', block)
                self.assertIn(
                    '<param name="onclick_action0" value="SetProperty(Mistuary.VideoAction.Cancel,false,home)"/>',
                    block,
                )
                self.assertIn(
                    '<param name="onclick_action" value="SetProperty(Mistuary.VideoAction.Path,$INFO[ListItem.Path],home)"/>',
                    block,
                )
                self.assertIn(
                    '<param name="onclick_action2" value="SetProperty(Mistuary.VideoAction.DBID,$INFO[ListItem.DBID],home)"/>',
                    block,
                )
                self.assertIn(
                    '<param name="onclick_action3" value="RunScript(script.mistuary.helper,action=video_item_action)"/>',
                    block,
                )
        self.assertNotIn("TVShowOnClickActionVar", self.home)
        self.assertNotIn("TVShowOnClickActionVar", self.variables)
        self.assertNotIn('id="626"', read("SkinSettings.xml"))
        self.assertNotIn("tvshow_onclick_", self.variables)

    def test_continue_rail_supports_four_actions_and_cancel(self):
        inc = read("Includes_Home.xml")
        rail = inc.split('<include name="HomeContinueWatchingRail">', 1)[1]
        rail = rail.split("<definition>", 1)[0]
        self.assertIn('<param name="onclick_action0">noop</param>', rail)
        self.assertIn('<param name="onclick_action2">noop</param>', rail)
        self.assertIn('<param name="onclick_action3">noop</param>', rail)
        self.assertIn(
            '<onclick condition="$PARAM[onclick_condition]">$PARAM[onclick_action0]</onclick>',
            inc,
        )
        self.assertIn(
            '<onclick condition="$PARAM[onclick_condition]">$PARAM[onclick_action2]</onclick>',
            inc,
        )
        self.assertIn(
            '<onclick condition="$PARAM[onclick_condition]">$PARAM[onclick_action3]</onclick>',
            inc,
        )
        self.assertIn(
            '<onunfocus>SetProperty(Mistuary.VideoAction.Cancel,true,home)</onunfocus>',
            inc,
        )

    def test_two_continue_watching_rows(self):
        self.assertIn('<param name="list_id" value="18010"/>', self.home)
        self.assertIn('<param name="list_id" value="18012"/>', self.home)
        self.assertEqual(self.home.count('<param name="rail_visible" value="false"/>'), 2)

    def test_rotation_uses_in_progress_movies(self):
        start = self.home.index('id="18011"')
        end = self.home.index('<!-- 第一行', start)
        block = self.home[start:end]
        self.assertIn(
            'special://skin/extras/playlists/home_inprogress_movies.xsp', block)
        self.assertIn('no_home_fanart_rotation', block)
        # 轮播分支必须先于静态兜底
        fanart = self.variables.split('name="HomeFanartVar"', 1)[1].split('</variable>', 1)[0]
        first_18011 = fanart.find('Container(18011).ListItem.Art(fanart)')
        first_18010 = fanart.find('Container(18010).ListItemAbsolute(0).Art(fanart)')
        self.assertGreater(first_18011, -1)
        self.assertGreater(first_18010, first_18011)

    def test_no_settled_infolabel(self):
        for name in ("Home.xml", "Includes_Home.xml", "Variables.xml"):
            with self.subTest(file=name):
                self.assertNotIn("ListItemSettled", read(name))

    def test_hero_layout_b(self):
        # include 默认值：首页用 202/258
        self.assertIn('<param name="ratings_top">202</param>', self.includes)
        self.assertIn('<param name="plot_top">258</param>', self.includes)
        self.assertIn('<top>$PARAM[ratings_top]</top>', self.includes)
        self.assertIn('<top>$PARAM[plot_top]</top>', self.includes)
        # 电影/电视剧页 11 个 Hero：200 / 215 / 271
        # （2026-11-23：顶部元数据 215、简介 271、「评分+技术参数」合并行 392，简介→该行间距 30）
        self.assertEqual(self.home.count('<param name="hero_top" value="200"/>'), 11)
        self.assertEqual(self.home.count('<param name="ratings_top" value="215"/>'), 11)
        self.assertEqual(self.home.count('<param name="plot_top" value="271"/>'), 11)
        self.assertEqual(self.home.count('<param name="tech_top" value="392"/>'), 11)
        # 新布局开关只有电影/电视剧页 11 实例开启；首页 2 实例保持默认（原样顶部评分行）
        self.assertEqual(self.home.count('<param name="compact_split" value="true"/>'), 11)
        self.assertIn('<param name="compact_split">false</param>', self.includes)
        self.assertEqual(self.home.count('<param name="hero_top" value="0"/>'), 2)
        # 媒体库行与首页「正在观看的电视剧」同高（spacer 818）
        for sid in ("5002001", "6002001"):
            with self.subTest(spacer=sid):
                block = self.home.split('value="%s"' % sid, 1)[1].split("</include>", 1)[0]
                self.assertIn('<param name="height" value="818"/>', block)

    def test_edit_widgets_dialog_height_adapts_to_row_count(self):
        """编辑小组件对话框按内容行数自适应高度。

        必须走 $PARAM 文本分派——Kodi 不在 <height> 数值标签和 <param value> 里解析 $VAR，
        用 $VAR 会让面板高度变 0、列表裸奔（2026-12-13 实机翻车）。"""
        dlg = self.settings_dialog
        win = read("Custom_1101_SettingsDialog.xml")
        # 布局用默认高度的 $PARAM 占位，不再写死 920/780，也不能用 $VAR
        self.assertIn('<height>$PARAM[panel_height]</height>', dlg)
        self.assertIn('<height>$PARAM[list_height]</height>', dlg)
        self.assertIn('<param name="height" value="$PARAM[panel_height]" />', dlg)
        self.assertNotIn('<height>920</height>', dlg)
        self.assertNotIn('<height>780</height>', dlg)
        self.assertNotIn('NaraSkinWidgetsPanelHeightVar', dlg)
        self.assertNotIn('NaraSkinWidgetsListHeightVar', dlg)
        # 沿用设置对话框专用 tint（非播放跟对话框透明度、播放中跟播放档），与其他设置对话框一致
        frame_call = dlg.split('<include content="NaraSettingsDialogFrame">', 1)[1].split('</include>', 1)[0]
        self.assertIn('<param name="tint" value="$VAR[NaraSettingsDialogTintVar]" />', frame_call)
        # 五个 content 各一个 include 传纯数字：面板/列表 = (n×78+2+140, n×78+2)
        # 行数：首页3/电视6/音乐7/电视剧8/电影9
        for content, rows in (("homewidgets", 3), ("tvwidgets", 6), ("musicwidgets", 7),
                              ("tvshowwidgets", 8), ("moviewidgets", 9)):
            panel, hlist = rows * 78 + 142, rows * 78 + 2
            block = win.split('settingsdialog_content),%s)' % content, 1)[1].split('</include>', 1)[0]
            self.assertIn('<param name="panel_height" value="%d" />' % panel, block)
            self.assertIn('<param name="list_height" value="%d" />' % hlist, block)
        # 布局默认兜底 = 电影 9 行
        self.assertIn('<param name="panel_height">844</param>', dlg)
        self.assertIn('<param name="list_height">704</param>', dlg)

    def test_music_album_grid_option_a(self):
        card = self.includes.split('<include name="HomeWidgetAlbumCard">', 1)[1]
        card = card.split('<include name="WidgetListSquare">', 1)[0]
        self.assertIn('<width>222</width>', card)
        self.assertIn('<height>222</height>', card)
        self.assertIn('mask_222x222_r9.png', card)
        self.assertIn('ring_card_224x224_r10.png', card)
        # 2026-12-13: 非专辑分支由 textbox 改成单行 label（top 233 / height 30）+ 聚焦滚动，
        # 修复长插件名在 222 宽下折行、第二行被 44 高度裁掉的问题。锁住这些值防止回退。
        self.assertIn('<top>233</top>', card)
        self.assertIn('<height>30</height>', card)
        self.assertIn('<label>$PARAM[single_label]</label>', card)
        self.assertIn('<scroll>$PARAM[focused]</scroll>', card)
        # 专辑分支仍是两行：专辑名 228 / 歌手 260
        self.assertIn('<top>228</top>', card)
        self.assertIn('<top>260</top>', card)

        square = self.includes.split('<include name="WidgetListSquare">', 1)[1]
        square = square.split('<include name="WidgetListCategories">', 1)[0]
        self.assertIn('<right>70</right>', square)
        self.assertIn('<itemlayout width="258" height="290">', square)
        self.assertIn('<focusedlayout width="258" height="290">', square)

    def test_music_categories_scaled_down(self):
        # 音乐页 7 张类别卡等比缩小，其他页走默认尺寸
        home = self.home
        for token in ('<param name="item_width" value="262"/>',
                      '<param name="card_width" value="200"/>',
                      '<param name="card_mask" value="shapes/mask_200x116_r9.png"/>'):
            self.assertIn(token, home)
        # 音乐 grouplist 内联 itemgap 28（三行完整、第4行随机专辑出屏）；
        # 影视页仍用 HomeVideoFirstPageListCommon 的 -160 负行距（大卡片自带空白）
        self.assertIn('<itemgap>-160</itemgap>', self.includes)
        music = self.home.split('<control type="grouplist" id="7001">', 1)[1]
        music = music.split('<pagecontrol>7010</pagecontrol>', 1)[0]
        self.assertIn('<itemgap>28</itemgap>', music)

    def test_tv_section_matches_music_layout(self):
        """首页电视分区与音乐页同一套行排版：grouplist 内联 itemgap 28、
        类别行抄音乐尺寸、其余 5 行用方卡 WidgetListPVRSquare。"""
        tv = self.home.split('<control type="grouplist" id="12001">', 1)[1]
        tv = tv.split('<include content="ImageWidget"', 1)[0]
        self.assertIn('<itemgap>28</itemgap>', tv)
        self.assertNotIn('WidgetGroupListCommon', tv)
        # 类别行传音乐页的卡片尺寸（原来走默认 276×160 / 面板 290）
        self.assertIn('<param name="card_height" value="116"/>', tv)
        self.assertIn('<param name="panel_height" value="130"/>', tv)
        # 其余 5 行全部换成方卡
        self.assertEqual(tv.count('<include content="WidgetListPVRSquare"'), 5)
        self.assertNotIn('content="WidgetListPVR"', tv)
        # 行顺序：类别 → 最近播放的频道 → 频道组 → 最近录制 → 定时器 → 保存的搜索
        order = [12200, 12500, 12300, 12400, 12600]
        positions = [tv.index('<param name="list_id" value="%d"/>' % i) for i in order]
        self.assertEqual(positions, sorted(positions))

    def test_tv_recently_added_row_is_gone(self):
        """「最近添加的频道」已删：pvr://channels/tv/*?view=dateadded 在 iptvsimple
        下永远返回 0 项（客户端不报频道添加时间），是死行；全部频道入口在
        「类别 → 频道」和「频道组 → 全部频道」各有一个，不必再来一行。"""
        self.assertNotIn('view=dateadded', self.home)
        self.assertNotIn('home_no_tv_recentlyaddedchannels_widget', self.home)
        self.assertNotIn('home_no_tv_recentlyaddedchannels_widget', self.settings_dialog)

    def test_tv_card_keeps_logo_uncropped(self):
        """频道 logo / 录制剧照都不是方图：卡片 keep 居中 + 玻璃底板，不能 scale 裁切。"""
        card = self.includes.split('<include name="HomeWidgetPVRCard">', 1)[1]
        card = card.split('<include name="WidgetListSquare">', 1)[0]
        self.assertIn('<texture>$VAR[NaraPVRCardThumbVar]</texture>', card)
        self.assertIn('<aspectratio>keep</aspectratio>', card)
        self.assertNotIn('<aspectratio>scale</aspectratio>', card)
        self.assertIn('shapes/round12.png', card)
        # 回落链：ChannelLogo → 剧照 → Icon → DefaultTVShows
        var = self.variables.split('<variable name="NaraPVRCardThumbVar">', 1)[1]
        var = var.split('</variable>', 1)[0]
        self.assertLess(var.index('ChannelLogo'), var.index('Art(thumb)'))
        self.assertIn('<value>DefaultTVShows.png</value>', var)

    def test_video_tail_categories_match_music_spec(self):
        """电影/电视剧页 tail 类型/类别行 + 电视页类别行：规格与音乐页 7900 一致。
        音乐页已实机验过：card 200×116、icon 145×77 @left47/centertop40、
        label 33/174/font22 @top66/h42；left 47/33 让图标与文字相对卡片正中。
        影视页仅 panel_top 保留 70（外层固定行高，
        与音乐页 grouplist 的 38px 布局偏移不同，照搬 6 会盖住标题）。
        """
        home = self.home
        # 下列规格音乐页(1处) + 影视页(4处) + 电视页(1处) = 6；panel_top 仅影视页 4（音乐页/电视页是 6）
        for token, n in (
                ('<param name="panel_top" value="70"/>', 4),
                ('<param name="panel_height" value="116"/>', 4),  # 影视页4（音乐页/电视页是130）
                ('<param name="card_height" value="116"/>', 6),
                ('<param name="card_mask" value="shapes/mask_200x116_r9.png"/>', 6),
                ('<param name="icon_width" value="145"/>', 6),
                ('<param name="icon_height" value="77"/>', 6),
                ('<param name="icon_left" value="47"/>', 6),
                ('<param name="label_left" value="33"/>', 6),
                ('<param name="label_top" value="66"/>', 6),
                ('<param name="icon_centertop" value="40"/>', 6),
                ('<param name="top" value="570"/>', 2)):
            self.assertEqual(home.count(token), n, token)

    def test_video_tail_genres_icons_wide_landscape(self):
        """影视页类型行图标改用横版（白色图案横向铺满 145×77 框），与音乐页视觉一致。
        原 genres/*.png 是 256×256 方图，keep 进 145×77 只显示 77×77（显小）；
        新 genres_wide/*.png 为 290×154（=145×77 的 2 倍超采样），图案已去透明边横向铺开。
        """
        variables = self.variables
        self.assertEqual(variables.count('genres_wide/'), 27)
        self.assertNotIn('>genres/', variables.split('<variable name="WidgetGenreIconVar">', 1)[1]
                         .split('</variable>', 1)[0])
        # 上移：行高 200→186、itemgap 20→4（吃掉卡片下方空白 + 收紧两行间隙）
        inc = read("Includes_HomeVideo.xml")
        self.assertIn('<height>186</height>', inc)
        self.assertIn('<itemgap>4</itemgap>', inc)

    def test_local_libraries_fall_back_to_helper_sources(self):
        """媒体库行统一走 helper（2026-12-25）：自动/Emby/本地三档 + 未装 helper 的 tags 兜底。
        自动档由 helper 看 library/video/emby_* 节点决定 Emby/本地，不再看 E4K 是否启用。"""
        home = self.home
        for kind, list_id, media in (("movies", "5700", "movies"),
                                     ("tvshows", "6600", "tvshows")):
            with self.subTest(kind=kind):
                no_widget = '!Skin.HasSetting(home_no_%s_libraries_widget)' % (
                    'movies' if kind == 'movies' else 'tvshows')
                # 自动档：helper 启用 + 两个开关都没开
                self.assertIn(
                    'condition="Library.HasContent(%s) + System.AddonIsEnabled(script.mistuary.helper) '
                    '+ !Skin.HasSetting(nara_libsrc_emby) + !Skin.HasSetting(nara_libsrc_local) '
                    '+ %s"' % (kind, no_widget),
                    home,
                )
                self.assertIn(
                    '<param name="content_path" value="plugin://script.mistuary.helper/?mode=libraries&amp;type=%s&amp;source=auto"/>' % media,
                    home,
                )
                # Emby 档：helper 启用 + 显式 Emby + E4K 启用
                self.assertIn(
                    'condition="Library.HasContent(%s) + System.AddonIsEnabled(script.mistuary.helper) '
                    '+ Skin.HasSetting(nara_libsrc_emby) + !Skin.HasSetting(nara_libsrc_local) '
                    '+ System.AddonIsEnabled(plugin.service.emby-next-gen) + %s"' % (kind, no_widget),
                    home,
                )
                self.assertIn(
                    '<param name="content_path" value="plugin://script.mistuary.helper/?mode=libraries&amp;type=%s&amp;source=emby"/>' % media,
                    home,
                )
                # 本地档：helper 启用 + 显式本地
                self.assertIn(
                    'condition="Library.HasContent(%s) + System.AddonIsEnabled(script.mistuary.helper) '
                    '+ Skin.HasSetting(nara_libsrc_local) + %s"' % (kind, no_widget),
                    home,
                )
                self.assertIn(
                    '<param name="content_path" value="plugin://script.mistuary.helper/?mode=libraries&amp;type=%s&amp;source=local"/>' % media,
                    home,
                )
                # 未装 helper：保留旧的 tags 节点兜底（仅 E4K 启用时）
                self.assertIn(
                    'condition="Library.HasContent(%s) + !System.AddonIsEnabled(script.mistuary.helper) '
                    '+ System.AddonIsEnabled(plugin.service.emby-next-gen) '
                    '+ [Skin.HasSetting(nara_libsrc_emby) | [!Skin.HasSetting(nara_libsrc_emby) + !Skin.HasSetting(nara_libsrc_local)]] '
                    '+ %s"' % (kind, no_widget),
                    home,
                )
                self.assertIn(
                    '<param name="content_path" value="videodb://%s/tags/"/>' % media,
                    home,
                )
                self.assertIn('<param name="list_id" value="%s"/>' % list_id, home)

        inc = read("Includes_HomeVideo.xml")
        self.assertEqual(
            inc.count('[System.AddonIsEnabled(plugin.service.emby-next-gen) | System.AddonIsEnabled(script.mistuary.helper)]'),
            2,
        )

    def test_library_source_setting(self):
        settings = read("SkinSettings.xml")
        media_group = settings.split('<control type="grouplist" id="610">', 1)[1]
        media_group = media_group.split('<control type="grouplist" id="622">', 1)[0]
        self.assertIn('<control type="button" id="628">', media_group)
        # 媒体库三项必须置顶，且内部顺序固定：来源 → 封面目录 → 同步封面
        self.assertLess(media_group.index('<control type="button" id="628">'),
                        media_group.index('<control type="button" id="710">'))
        self.assertLess(media_group.index('<control type="button" id="710">'),
                        media_group.index('<control type="button" id="725">'))
        self.assertLess(media_group.index('<control type="button" id="725">'),
                        media_group.index('<control type="button" id="707">'))
        home_group = settings.split('<control type="grouplist" id="700">', 1)[1]
        home_group = home_group.split('<control type="grouplist" id="600">', 1)[0]
        self.assertNotIn('id="628"', home_group)
        self.assertIn(
            '<onclick>Skin.SelectBool(31850, 31851|nara_libsrc_auto, 31852|nara_libsrc_emby, 31853|nara_libsrc_local)</onclick>',
            settings,
        )
        self.assertIn('<onclick>ReloadSkin()</onclick>', settings)
        source_var = self.variables.split('<variable name="NaraHomeLibrarySourceLabelVar">', 1)[1]
        source_var = source_var.split('</variable>', 1)[0]
        self.assertIn('Skin.HasSetting(nara_libsrc_local)', source_var)
        self.assertIn('Skin.HasSetting(nara_libsrc_emby)', source_var)
        self.assertIn('<value>$LOCALIZE[31851]</value>', source_var)
        help_var = self.variables.split('<variable name="SkinSettingsHelpTextVar">', 1)[1]
        help_var = help_var.split('</variable>', 1)[0]
        self.assertIn(
            '<value condition="Control.HasFocus(628)">$LOCALIZE[31854]</value>',
            help_var,
        )
        first_category = help_var.find('<value condition="Container(9000).HasFocus(')
        self.assertGreater(first_category, -1)
        self.assertLess(help_var.find('Control.HasFocus(628)'), first_category)

    def test_hidden_rail_does_not_leave_trailing_spacer(self):
        self.assertIn(
            '$PARAM[rail_visible] + $PARAM[media_row_visible]', self.includes)
        self.assertIn(
            '$PARAM[rail_visible] + ![$PARAM[media_row_visible]]', self.includes)

    def test_home_hero_falls_back_to_tv_only(self):
        # 18012 在 property 为空且电影行也空时也要显示
        self.assertIn(
            'String.IsEmpty(Window(home).Property(Home.LibHero)) + [!Integer.IsGreater(Container(18010).NumItems,0) | Skin.HasSetting(home_no_inprogress_movies_widget)]',
            self.home)
        # 18010 在剧集行变空时重新接管
        self.assertIn(
            '!Integer.IsGreater(Container(18012).NumItems,0) | Skin.HasSetting(home_no_inprogress_movies_widget)] + Integer.IsGreater(Container(18010).NumItems,0)',
            self.home)

    def test_nav_and_back(self):
        self.assertIn(
            '<ondown condition="!Integer.IsGreater(Container(18010).NumItems,0) + Integer.IsGreater(Container(18012).NumItems,0)">18012</ondown>',
            self.home)
        nav = self.includes.split('<include name="HomeLibNavigation">', 1)[1].split('</include>', 1)[0]
        self.assertIn('<onback>9000</onback>', nav)
        self.assertIn('Container($PARAM[list_id]).Position(0)', nav)

    def test_empty_state_waits_for_loading(self):
        self.assertIn(
            '!Container(18010).IsUpdating + !Integer.IsGreater(Container(18012).NumItems,0) + !Container(18012).IsUpdating',
            self.home)

    def test_empty_state_distinguishes_local_library(self):
        self.assertIn(
            '!Library.HasContent(movies) + !Library.HasContent(tvshows)',
            self.home)
        self.assertIn(
            'Library.HasContent(movies) | Library.HasContent(tvshows)',
            self.home)
        self.assertIn('$LOCALIZE[31849]', self.home)
        for cid in (31835, 31836, 31849):
            for lang in ("zh_cn", "en_gb"):
                with self.subTest(id=cid, lang=lang):
                    po = (ROOT / "language" / ("resource.language.%s" % lang) / "strings.po").read_text(
                        encoding="utf-8")
                    self.assertIn('msgctxt "#%d"' % cid, po)

    def test_fanart_fallbacks(self):
        fanart = self.variables.split('name="HomeFanartVar"', 1)[1].split('</variable>', 1)[0]
        self.assertIn('Container.ListItem.Art(landscape)', fanart)
        self.assertNotIn('Container.ListItem.Art(thumb)', fanart)
        self.assertIn('Container(5200).ListItem.Art(fanart)', self.variables)
        self.assertIn('Container(6200).ListItem.Art(fanart)', self.variables)
        self.assertIn('Container(18012).ListItemAbsolute(0).Art(fanart)', self.variables)
        self.assertNotIn('emby.library.art', self.variables)


if __name__ == "__main__":
    unittest.main()
