# -*- coding: utf-8 -*-
"""电源菜单「重启 Kodi」契约（CoreELEC / LibreELEC）。

锁 2026-12-25 形态：
- 新增表达式 nara_can_restart_app（CE / 原生 LE / 定制 LE）；
- 按钮顺序：退出 → 待机 → 休眠 → 关机 → 重启 → 重启 Kodi → 重启至 Android → 设置；
- 重启 Kodi（id=110）居中、onclick=RestartApp()、只在 CE/LE 显示；退出按钮不动；
- 高度表 26 条：CE/定制 LE 8 条、原生 LE 8 条、其它非 Windows 8 条、Windows 2 条，
  每条高度都等于 82 + 60 × 可见项数。
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
XML = ROOT / "xml"
LANG = ROOT / "language"


def read(name):
    return (XML / name).read_text(encoding="utf-8")


def read_po(lang):
    return (LANG / ("resource.language.%s" % lang) / "strings.po").read_text(encoding="utf-8")


BUTTON_ORDER = ["103", "106", "107", "104", "105", "110", "109", "108"]


def parse_power_layout(xml_text):
    start = xml_text.index('<include name="NaraPowerMenuLayout">')
    end = xml_text.index("\n\t</include>", start)
    return xml_text[start:end]


class PowerMenuRestartTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xml = read("Includes_DialogGlass.xml")
        cls.layout = parse_power_layout(cls.xml)

    def test_expression(self):
        self.assertIn(
            '<expression name="nara_can_restart_app">System.HasAddon(service.coreelec.settings) '
            '| System.HasAddon(service.libreelec.settings) | System.CanRebootToEmmc</expression>',
            self.xml,
        )
        # 原表达式不动
        self.assertIn(
            '<expression name="nara_can_reboot_to_android">System.HasAddon(service.coreelec.settings) '
            '| System.CanRebootToEmmc</expression>',
            self.xml,
        )

    def test_button_order(self):
        grouplist = self.layout.split('<control type="grouplist" id="9000">', 1)[1]
        ids = re.findall(r'<control type="button" id="(\d+)">', grouplist)
        self.assertEqual(ids, BUTTON_ORDER)
        self.assertIn("<defaultcontrol>108</defaultcontrol>", grouplist)

    def test_restart_kodi_button(self):
        block = self.layout.split('<control type="button" id="110">', 1)[1].split("</control>", 1)[0]
        self.assertIn("<label>$LOCALIZE[31869]</label>", block)
        self.assertIn("<onclick>RestartApp()</onclick>", block)
        self.assertIn("<visible>$EXP[nara_can_restart_app]</visible>", block)
        # 与其它按钮同样居中、同样字体
        self.assertIn("<align>center</align>", block)
        self.assertIn("<aligny>center</aligny>", block)
        self.assertIn("<font>font26</font>", block)

    def test_exit_button_unchanged(self):
        block = self.layout.split('<control type="button" id="103">', 1)[1].split("</control>", 1)[0]
        self.assertIn("<visible>System.ShowExitButton</visible>", block)
        self.assertIn("<onclick>Quit()</onclick>", block)

    def test_reboot_to_android_button_kept(self):
        block = self.layout.split('<control type="button" id="109">', 1)[1].split("</control>", 1)[0]
        self.assertIn("<visible>$EXP[nara_can_reboot_to_android]</visible>", block)
        self.assertIn('System.ExecWait(&quot;/usr/sbin/rebootfromnand&quot;)', block)
        self.assertIn("<onclick>Reset()</onclick>", block)

    def _rows(self):
        head = self.layout.split('<control type="grouplist" id="9000">', 1)[0]
        rows = re.findall(
            r"<control type=\"image\">\s*<centerleft>50%</centerleft>\s*<top>180</top>\s*"
            r"<width>340</width>\s*<height>(\d+)</height>.*?<visible>([^<]+)</visible>\s*</control>",
            head, re.S)
        return [(int(h), v.strip()) for h, v in rows]

    def test_height_table_groups(self):
        rows = self._rows()
        self.assertEqual(len(rows), 26)

        ce = [h for h, v in rows
              if "$EXP[nara_can_reboot_to_android]" in v and "nara_can_restart_app" not in v]
        le = [h for h, v in rows
              if "$EXP[nara_can_restart_app]" in v and "!$EXP[nara_can_restart_app]" not in v
              and "!$EXP[nara_can_reboot_to_android]" in v]
        other = [h for h, v in rows
                 if "!$EXP[nara_can_restart_app]" in v and "!$EXP[nara_can_reboot_to_android]" in v]
        win = [h for h, v in rows if v.startswith("System.Platform.Windows")]

        self.assertEqual(ce, [562, 502, 502, 442, 502, 442, 442, 382])
        self.assertEqual(le, [502, 442, 442, 382, 382, 322, 262, 202])
        self.assertEqual(other, [442, 382, 382, 322, 322, 262, 202, 142])
        self.assertEqual(win, [202, 142])

    def test_every_row_height_matches_visible_buttons(self):
        """按每行自己的条件算可见项数，高度必须 = 82 + 60 × 项数。"""
        flags = {
            "System.Platform.Windows": False,
            "System.ShowExitButton": False,
            "System.CanSuspend": False,
            "System.CanHibernate": False,
            "System.CanReboot": False,
            "System.CanPowerDown": False,
            "restart_app": False,
            "reboot_android": False,
        }

        def count_buttons(f):
            n = 0
            n += 1 if f["System.ShowExitButton"] else 0
            n += 1 if f["System.CanSuspend"] and not f["System.Platform.Windows"] else 0
            n += 1 if f["System.CanHibernate"] and not f["System.Platform.Windows"] else 0
            n += 1 if f["System.CanPowerDown"] and not f["System.Platform.Windows"] else 0
            n += 1 if f["System.CanReboot"] and not f["System.Platform.Windows"] else 0
            n += 1 if f["restart_app"] else 0
            n += 1 if f["reboot_android"] else 0
            n += 1  # 设置
            return n

        for height, visible in self._rows():
            f = dict(flags)
            terms = [t.strip() for t in visible.split(" + ")]
            names = set()
            for term in terms:
                neg = term.startswith("!")
                name = term[1:] if neg else term
                if name == "$EXP[nara_can_restart_app]":
                    f["restart_app"] = not neg
                    names.add("restart_app")
                elif name == "$EXP[nara_can_reboot_to_android]":
                    f["reboot_android"] = not neg
                    names.add("reboot_android")
                else:
                    self.assertIn(name, f, "未知条件项: %s" % term)
                    f[name] = not neg
                    names.add(name)
            if "nara_can_restart_app" not in visible and f["reboot_android"]:
                f["restart_app"] = True
            # 皮肤约定：能休眠即认为也能待机（Hibernate 行不写 Suspend）
            if f["System.CanHibernate"] and "System.CanSuspend" not in names:
                f["System.CanSuspend"] = True
            expected = 82 + 60 * count_buttons(f)
            self.assertEqual(height, expected, "%s -> %d != %d" % (visible, height, expected))

    def test_strings_31869(self):
        self.assertIn('msgctxt "#31869"\nmsgid "Restart Kodi"\nmsgstr "重启 Kodi"', read_po("zh_cn"))
        self.assertIn('msgctxt "#31869"\nmsgid "Restart Kodi"\nmsgstr "Restart Kodi"', read_po("en_gb"))


if __name__ == "__main__":
    unittest.main()
