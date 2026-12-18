"""商品标题及 Excel 导出回归测试：python -m unittest test_excel_titles。"""
import io
import unittest
from datetime import datetime, timezone

import pandas as pd
from openpyxl import load_workbook

from modules.mod_07_excel import (
    MODULE_VERSION, get_component_example, get_download_filename, process_excel, simplify_title,
)


SCENE_PATH = '"\\\\docs\\nike商品部\\HO26 OnLocation\\IMAGE\\1440x1920\\TS0002-010_LSC_1440x1920.jpg"'


def _jordan_sheet(scene=SCENE_PATH):
    head = [None, '二级 标题/文案/TAB', '三级 标题/文案/TAB', 'local', '序号', 'SKU', 'link', '产品图link', 'CN', '科技卖点标签', '到手价']
    rows = [[None] * len(head), head,
            [None, '男子', '羽绒/棉服', None, 1, 'TS0001-010', None, 'https://img.test/1.png', '男子羽绒夹克', '全长拉链', 999],
            [None, None, None, '✅', 2, 'TS0002-010', scene, 'https://img.test/2.png', '男子羽绒夹克', '全长拉链', 1699]]
    buf = io.BytesIO()
    pd.DataFrame(rows).to_excel(buf, index=False, header=False)
    return buf.getvalue()


def _jpg():
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (8, 8), (90, 90, 90)).save(buf, 'JPEG')
    return buf.getvalue()


def _scene_page():
    from modules.mod_07_excel import render_ui
    render_ui()


class ExcelTitleTests(unittest.TestCase):
    CASES = [
        ("男子法式毛圈长裤 CLUB FN3802", "舒适", "男子毛圈长裤"),
        ("男子法式毛圈长裤 CLUB FN3802", "毛圈", "男子法式长裤"),
        ("男子毛圈长裤 CLUB FN3802", "毛圈", "男子经典长裤"),
        ("TECH 男子撞色直筒针织长裤 IF1324", "顺滑", "男子针织长裤"),
        ("女子 OVERSIZE 风针织套头连帽衫 IF0329", "宽松", "女子针织卫衣"),
        ("THERMA-FIT 男子薄绒全长拉链开襟连帽衫IF2866", "保暖", "男子薄绒卫衣"),
        ("SPORTSWEAR 女子仿羊羔绒夹克 HV2071", "厚实", "女子羊羔绒夹克"),
        ("新年款男子加绒长裤 CLUB 马年限定 IQ3709", "加绒", "男子经典长裤"),
        ("Serena Williams Design女子高腰针织长裤HF9595", "高腰", "女子针织长裤"),
        ("女子高腰长裤HF9595", "高腰", "女子经典长裤"),
        ("男子透气毛圈长裤 FN3802", "", "男子透气长裤"),
        ("男子运动鞋AIR MAX MOTO 2K IQ7592", "缓震", "男子经典运动鞋"),
        ("女子透气背心FN1001", "", "女子透气背心"),
        ("男子宽松卫裤FN1002", "", "男子宽松长裤"),
        ("女子连衣裙FN1003", "", "女子经典连衣裙"),
        ("男子保暖针织衫FN1004", "", "男子保暖针织衫"),
        ("男子防风外套FN1005", "", "男子防风外套"),
        ("女子速干Ｔ－ＳＨＩＲＴFN1006", "", "女子速干T恤"),
        ("幼童加绒连 裤 裙FN1007", "", "幼童加绒连裤裙"),
        ("男子保暖坎肩FN1008", "", "男子保暖马甲"),
        ("女子百褶裙FN1009", "", "女子经典半身裙"),
        ("男子保暖冬季新品FN1010", "", "男子保暖服装"),
        ("男子运动服装FN1011", "", "男子运动服装"),
        ("马年限定幼童加绒连裤裙秋季女童IU5478", "加绒", "幼童经典连裤裙"),
        ("马年限定幼童加绒连裤裙秋季女童IU5478", "", "幼童加绒连裤裙"),
        ("男子运动衫FN0001", "", "男子经典运动衫"),
        ("女子运动衫FN0001", "", "女子经典运动衫"),
        ("男子运动靴FQ0001", "", "男子经典运动靴"),
        ("女子运动靴FQ0001", "", "女子经典运动靴"),
        ("NIKE WINFLO 11 女子公路跑步鞋IM3381", "", "女子公路跑步鞋"),
        ("NIKE WINFLO 11 女子公路跑步鞋IM3381", "公路缓震", "女子经典跑步鞋"),
        ("男子轻盈越野跑步鞋FQ0001", "越野", "男子轻盈跑步鞋"),
        ("女子专业跑步鞋夏公路透气JOURNEY RUN IR1523", "轻盈", "女子透气跑步鞋"),
        ("女子专业跑步鞋夏公路透气JOURNEY RUN IR1523", "透气", "女子公路跑步鞋"),
        ("男子气柱运动鞋SHOX RIDE 2 IO4296", "回弹", "男子气柱运动鞋"),
        ("男子气柱运动鞋SHOX RIDE 2 IO4296", "气柱", "男子经典运动鞋"),
        ("男子公路专业跑步鞋透气官方WINFLO 11 IH7328", "", "男子透气跑步鞋"),
        ("INTERACT RUN女公路跑步鞋秋透气轻便运动FD2292", "透气", "女子轻便跑步鞋"),
        ("男子专业跑步鞋夏季公路竞速STREAKFLY 2 IO8268", "回弹", "男子公路跑步鞋"),
        ("女子运动鞋透气轻便缓震支撑抓地舒适HF1233", "日常", "女子透气运动鞋"),
        ("迈柔女子缓震运动鞋复古跑鞋风VOMERO 5 IB7253", "", "女子缓震运动鞋"),
        ("女子透气运动鞋复古跑鞋风跑步LD-1000 IO0179", "复古", "女子透气运动鞋"),
        ("女子公路跑鞋IM3381", "", "女子公路跑步鞋"),
        ("女子跑步鞋IM3381", "", "女子经典跑步鞋"),
        ("THERMA-FIT男子越野跑步马甲冬季棉服保暖FZ0002", "", "男子保暖马甲"),
        ("男子冬季棉服保暖FZ0002", "", "男子保暖夹克"),
        ("女子经典卫衣", "", "女子经典卫衣"),
        ("AIR MONARCH IV男子训练鞋老爹鞋IQ9792", "", "男子经典训练鞋"),
    ]

    def test_titles(self):
        for name, feature, expected in self.CASES:
            with self.subTest(name=name, feature=feature):
                self.assertEqual(simplify_title(pd.Series({'名称': name, '卖点': feature})), expected)

    def test_components(self):
        self.assertEqual(get_component_example("幼童经典连裤裙"), "类型=下装模特, 模式=跑图")
        for title in ["女子经典连衣裙", "男子宽松长裤"]:
            self.assertEqual(get_component_example(title), "类型=下装模特, 模式=跑图")
        for title in ["女子透气背心", "男子保暖针织衫", "男子防风外套"]:
            self.assertEqual(get_component_example(title), "类型=上装模特, 模式=跑图")
        for title in ["男子经典运动衫", "男子保暖马甲"]:
            self.assertEqual(get_component_example(title), "类型=上装模特, 模式=跑图")
        for gender in ["男子", "女子"]:
            self.assertEqual(get_component_example(gender + "经典运动靴"),
                             f"类型=鞋子静物A（{gender}）, 模式=跑图")

    def test_excel_round_trip(self):
        source = pd.DataFrame([["模块", "名称", "商品卖点"]] +
                              [["商品", name, feature] for name, feature, _ in self.CASES])
        uploaded = io.BytesIO()
        source.to_excel(uploaded, index=False, header=False)
        uploaded.seek(0)
        result, exported = process_excel(uploaded)
        expected = [title for _, _, title in self.CASES]
        self.assertEqual(result['中文名称'].tolist(), expected)
        workbook = pd.ExcelFile(exported)
        self.assertEqual(workbook.sheet_names, ['首页线框', '最终视觉稿'])
        self.assertEqual(pd.read_excel(workbook, sheet_name='首页线框')['中文名称'].tolist(), expected)
        exported.seek(0)
        styled_workbook = load_workbook(exported)
        sheet = styled_workbook['首页线框']
        title_column = result.columns.get_loc('中文名称') + 1
        for row_number, title in enumerate(expected, start=2):
            with self.subTest(exported_title=title):
                cell = sheet.cell(row=row_number, column=title_column)
                if title.endswith('服装'):
                    self.assertEqual(cell.fill.patternType, 'solid')
                    self.assertEqual(cell.fill.fgColor.rgb, 'FFFFC7CE')
                else:
                    self.assertIsNone(cell.fill.patternType)
                for other_cell in sheet[row_number]:
                    if other_cell.column != title_column:
                        self.assertIsNone(other_cell.fill.patternType)
        styled_workbook.close()

    def test_download_date_uses_china_timezone(self):
        self.assertEqual(get_download_filename(datetime(2026, 10, 28, 17, tzinfo=timezone.utc)),
                         '10月29日线框提取.xlsx')
        self.assertEqual(get_download_filename(datetime(2026, 12, 31, 17, tzinfo=timezone.utc)),
                         '1月1日线框提取.xlsx')

    def test_page_renders(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string('from modules.mod_07_excel import render_ui\nrender_ui()').run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.title[0].value, '表格转化')
        self.assertEqual(app.caption[0].value, f'v{MODULE_VERSION}')
        # 两个入口，默认 Nike 奥莱
        self.assertEqual([b.label for b in app.button], ['Nike 奥莱', 'Nike Jordan'])
        self.assertEqual(app.button(key='excel-brand-outlet').proto.type, 'primary')

    def test_switch_to_jordan(self):
        from streamlit.testing.v1 import AppTest
        from modules import mod_07_excel_jordan as jordan
        app = AppTest.from_string('from modules.mod_07_excel import render_ui\nrender_ui()').run()
        app.button(key='excel-brand-jordan').click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.query_params['brand'], ['jordan'])
        self.assertEqual(app.caption[0].value, f'v{jordan.MODULE_VERSION}')
        self.assertEqual(app.button(key='excel-brand-jordan').proto.type, 'primary')
        self.assertEqual(app.button(key='excel-brand-outlet').proto.type, 'secondary')

    def test_jordan_rules(self):
        """乔丹店运营表：按表头认列，输出列名对应 Figma 图层，科技卖点归到组件变体（SKU 为虚构）"""
        from modules import mod_07_excel_jordan as jordan
        head = [None, None, '二级 标题/文案/TAB', '三级 标题/文案/TAB', 'local', '序号', 'SKU', 'link', '产品图link',
                'CN', 'CN Reason-To-Buy', '科技卖点标签', '到手价', 'LINK']
        blank = [None] * len(head)
        def row(level2, level3, local, no, sku, cn, tag, price, scene=None):
            return [None, None, level2, level3, local, no, sku, scene, f'https://img.test/{sku}.png',
                    cn, tag, tag, price, 'PDP']
        sheet = [blank, head,
                 row('男子', '羽绒/棉服', None, 1, 'TS0001-010', '男子防风防水三合一两件套羽绒内胆夹克硬壳冲锋衣', '全长拉链开襟', 2999),
                 row(None, None, '✅', 2, 'TS0002-010', '男子羽绒夹克', '全长拉链开襟设计', 1699, SCENE_PATH),
                 row(None, None, None, 3, 'TS0003-010', 'THERMA-FIT 锁热科技男子拒水马甲', '双向拉链开襟设计', 899),
                 row(None, '裤装', None, 1, 'TS0004-010', 'JORDAN 男子足球夹克', '松紧抽绳 专属贴合', 1099),
                 row(None, None, '✅', 2, 'TS0005-010', '#N/A', '#N/A', 699),
                 row(None, None, None, 3, 'TS0006-010', 'DRI-FIT 速干科技男子长袖上衣', '导湿速干 保持干爽', 299),
                 [None] * 3 + ['探索更多'] + [None] * 10,
                 row('女子/儿童', None, None, 1, 'TS0007-010', '女子长裤', '弹性腰部', 499)]
        uploaded = io.BytesIO()
        pd.DataFrame(sheet).to_excel(uploaded, index=False, header=False)
        uploaded.seek(0)
        result, exported = jordan.process_excel(uploaded)
        self.assertEqual(list(result.columns), jordan.OUTPUT_COLUMNS)
        # 女子页不收；每组大卡（local ✅）固定排第 3，其余按原序号
        self.assertEqual(result['SKU'].tolist(), ['TS0001-010', 'TS0003-010', 'TS0002-010',
                                                  'TS0004-010', 'TS0006-010', 'TS0005-010'])
        self.assertEqual(result['序号'].tolist(), [1, 2, 3, 1, 2, 3])
        self.assertEqual(result['分组'].tolist(), ['羽绒/棉服'] * 3 + ['裤装'] * 3)
        self.assertEqual(result['卡片'].tolist(), ['商品卡_服饰', '商品卡_服饰', '商品卡_大'] * 2)
        # 大卡用 Z 列场景图；没填场景图时退回产品图并标红
        self.assertEqual(result['产品图link'][2], SCENE_PATH.strip('"'))  # 去掉「复制文件地址」带的引号
        self.assertEqual(result['产品图link'][0], 'https://img.test/TS0001-010.png')
        self.assertEqual(result['产品图link'][5], 'https://img.test/TS0005-010.png')
        self.assertEqual(result['图片来源'].tolist(), ['产品图', '产品图', 'Z列场景图（共享盘，待上传）',
                                                   '产品图', '产品图', '产品图（缺场景图）'])
        self.assertEqual(result['CN'].tolist(), ['男子三合一冲锋衣', '男子拒水马甲', '男子羽绒夹克',
                                                 '男子足球夹克', '男子长袖上衣', ''])
        self.assertEqual(result['科技卖点标签'].tolist(), ['全长拉链', '双向拉链', '全长拉链', '松紧抽绳', '导湿速干', ''])
        # 素材图：大卡有场景图 → 场景图；其余按名称；名称为空（#N/A）且缺场景图 → 空、标红
        self.assertEqual(result['素材图'].tolist(), ['模特_上装图', '模特_上装图', '场景图', '模特_上装图', '模特_上装图', ''])
        self.assertEqual(result['组件示例'][0], '商品类型=模特_上装图')  # 小卡没有科技卖点标签
        self.assertEqual(result['组件示例'][2], '商品类型=场景图, Property 1=全长拉链')
        self.assertEqual(result['组件示例'][5], '')
        self.assertEqual(result['到手价'].tolist(), [2999, 899, 1699, 1099, 299, 699])
        workbook = load_workbook(exported)
        self.assertEqual(workbook.sheetnames, ['首页线框', '最终视觉稿'])
        sheet = workbook['首页线框']
        for column in ('CN', '素材图', '科技卖点标签'):
            col = jordan.OUTPUT_COLUMNS.index(column) + 1
            self.assertEqual(sheet.cell(row=7, column=col).fill.fgColor.rgb, 'FFFFC7CE')  # #N/A 那行标红
            self.assertIsNone(sheet.cell(row=2, column=col).fill.patternType)
        source_col = jordan.OUTPUT_COLUMNS.index('图片来源') + 1
        self.assertEqual(sheet.cell(row=7, column=source_col).fill.fgColor.rgb, 'FFFFC7CE')
        self.assertEqual(sheet.cell(row=4, column=source_col).fill.fgColor.rgb, 'FFFFC7CE')  # 共享盘路径待上传
        self.assertIsNone(sheet.cell(row=2, column=source_col).fill.patternType)
        workbook.close()
        self.assertEqual(jordan.get_download_filename(datetime(2026, 10, 28, 17, tzinfo=timezone.utc)),
                         '10月29日乔丹线框提取.xlsx')

    def test_jordan_tech_tags(self):
        from modules.mod_07_excel_jordan import identify_tech_tag
        for text, name, expected in [
            ('可拆式拉链设计', '', '可拆拉链'), ('全长拉链开襟连帽衫', '', '全长拉链'),
            ('摇粒绒面料 舒适穿着', '', '摇粒绒面'), ('轻微落肩设计 超宽松版型', '', '宽松版型'),
            ('加绒针织面料 舒适穿着', '', '加绒针织'), ('弹性腰部 理想贴合', '', '弹性腰部'),
            ('经典版型 是日常休闲', '', '经典版型'), ('', 'THERMA-FIT 男子夹克', '保暖性能'),
            ('#N/A', '', ''), ('', '男子长裤', ''),
        ]:
            with self.subTest(text=text, name=name):
                self.assertEqual(identify_tech_tag(text, name), expected)

    def test_jordan_material_types(self):
        from modules.mod_07_excel_jordan import get_material_type
        for name, title, scene, expected in [
            ('男子羽绒夹克', '男子羽绒夹克', True, '场景图'),
            ('男子羽绒夹克', '男子羽绒夹克', False, '模特_上装图'),
            ('小飞人卫衣系列男子长裤', '男子经典长裤', False, '模特_下装图'),
            ('女子网球裙', '女子经典半身裙', False, '模特_下装图'),
            ('男子运动套装', '男子运动套装', False, '模特_全身图'),
            ('AIR JORDAN 1 男子运动鞋', '男子经典运动鞋', False, '静物_男鞋_A图'),
            ('女子篮球鞋', '女子经典篮球鞋', False, '静物_女鞋_A图'),
            ('大童运动鞋', '大童经典运动鞋', False, '静物_大童鞋_A图'),
            ('婴童运动鞋', '婴童经典运动鞋', False, '静物_婴童鞋_A图'),
            ('JORDAN 棒球帽', '男子经典服装', False, '静物_配件'),
            ('JORDAN 腰包', '男子经典服装', False, '静物_配件'),
            ('男子 OVERSIZE 风加绒全长拉链开襟连帽衫', '男子加绒卫衣', False, '模特_上装图'),
            ('男子面包服', '男子经典服装', False, '模特_上装图'),
            ('男子 POLO 衫', '男子经典T恤', False, '模特_上装图'),
            ('#N/A', '', False, ''),
        ]:
            with self.subTest(name=name, scene=scene):
                self.assertEqual(get_material_type(name, title, scene), expected)

    def test_jordan_chinese_links(self):
        """带中文的网址编码后输出；file:/// 编码过的中文路径还原，补传时按真实文件名对上"""
        from modules import mod_07_excel_jordan as jordan
        from tools import scene_uploader
        raw = 'https://img.test/JF1108-133-素材图 1.png?etag=1&v=2'
        encoded = 'https://img.test/JF1108-133-%E7%B4%A0%E6%9D%90%E5%9B%BE%201.png?etag=1&v=2'
        self.assertEqual(jordan._link(raw), encoded)
        self.assertEqual(jordan._link(encoded), encoded)
        self.assertEqual(jordan._link(raw), scene_uploader.encode_url(raw))  # 与小工具一致
        sheet = pd.read_excel(io.BytesIO(_jordan_sheet(raw)), header=None)
        sheet = sheet.replace('https://img.test/1.png', raw)
        buf = io.BytesIO()
        sheet.to_excel(buf, index=False, header=False)
        result, exported = jordan.process_excel(io.BytesIO(buf.getvalue()))
        self.assertEqual(result['产品图link'].tolist(), [encoded, encoded])  # 小卡产品图、大卡场景图
        self.assertEqual(pd.read_excel(exported)['产品图link'].tolist(), [encoded, encoded])
        result, _ = jordan.process_excel(io.BytesIO(_jordan_sheet('file:///C:/a/%E7%B4%A0%E6%9D%90%E5%9B%BE.png')))
        self.assertEqual(jordan.pending_scenes(result), [('素材图.png', 'C:\\a\\素材图.png')])
        self.assertEqual(jordan._link('file://docs/nike%E5%95%86%E5%93%81%E9%83%A8/b.jpg'), '\\\\docs\\nike商品部\\b.jpg')

    def test_jordan_scene_links(self):
        from modules import mod_07_excel_jordan as jordan
        self.assertTrue(jordan.is_local_path(r'\\docs\a\b.jpg'))
        self.assertTrue(jordan.is_local_path(r'C:\Users\a\b.jpg'))
        self.assertTrue(jordan.is_local_path('file:///C:/a/b.jpg'))
        self.assertFalse(jordan.is_local_path('https://img.test/b.jpg'))
        self.assertEqual(jordan.scene_file_name(SCENE_PATH.strip('"')), 'TS0002-010_LSC_1440x1920.jpg')
        # Z 列是网址时直接用，不用补传
        result, _ = jordan.process_excel(io.BytesIO(_jordan_sheet('https://img.test/scene.jpg')))
        self.assertEqual(result['图片来源'][1], 'Z列场景图')
        self.assertEqual(jordan.pending_scenes(result), [])
        result, _ = jordan.process_excel(io.BytesIO(_jordan_sheet()))
        self.assertEqual(jordan.pending_scenes(result), [('TS0002-010_LSC_1440x1920.jpg', SCENE_PATH.strip('"'))])
        done = jordan.apply_scene_urls(result, {'ts0002-010_lsc_1440x1920.jpg': 'https://rako.im/api/plugin/scene/x.jpg'})
        self.assertEqual(done['产品图link'][1], 'https://rako.im/api/plugin/scene/x.jpg')
        self.assertEqual(done['图片来源'][1], 'Z列场景图（rako.im 暂存 7 天）')
        self.assertEqual(result['图片来源'][1], 'Z列场景图（共享盘，待上传）')  # 原表不改

    def test_jordan_scene_upload_page(self):
        """登录用户在乔丹页上传表格 + 场景图：按文件名对上，下载的表格里是 rako.im 网址"""
        import tempfile
        from pathlib import Path
        from unittest import mock
        from streamlit.testing.v1 import AppTest
        from modules import auth, mod_stats, scene_store

        def upload(name, data, file_id):
            f = io.BytesIO(data)
            f.name, f.file_id = name, file_id
            return f
        sheet = upload('1-男子.xlsx', _jordan_sheet(), 'sheet')
        scenes = [upload('TS0002-010_LSC_1440x1920.JPG', _jpg(), 'img1'), upload('别的图.jpg', _jpg(), 'img2')]

        def fake_uploader(*args, key=None, **kwargs):
            return scenes if key == 'jordan-scene-files' else sheet

        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(scene_store, 'DIR', Path(tmp)), \
             mock.patch.object(auth, 'current_user', return_value={'username': '测试'}), \
             mock.patch.object(mod_stats, 'record_excel_cleaning'), \
             mock.patch('streamlit.file_uploader', side_effect=fake_uploader):
            at = AppTest.from_function(_scene_page)
            at.query_params['brand'] = 'jordan'
            at.run(timeout=30)
            self.assertEqual(len(at.exception), 0, at.exception)
            self.assertIn('别的图.jpg', at.warning[0].value)  # 不在 Z 列里的图提示没用上
            self.assertIn('都已上传', at.success[0].value)
            self.assertEqual(len(list(Path(tmp).iterdir())), 1)
            at.run(timeout=30)  # 页面重跑不重复存
            self.assertEqual(len(list(Path(tmp).iterdir())), 1)
            df = at.dataframe[0].value
            self.assertTrue(df['产品图link'][1].startswith('https://rako.im/api/plugin/scene/'))
            self.assertEqual(df['图片来源'][1], 'Z列场景图（rako.im 暂存 7 天）')

    def test_jordan_scene_upload_guest(self):
        """访客：提示登录后才能上传场景图，不出上传框"""
        from unittest import mock
        from streamlit.testing.v1 import AppTest
        from modules import mod_stats, trial
        sheet = io.BytesIO(_jordan_sheet())
        sheet.name, sheet.file_id = '1-男子.xlsx', 'sheet'
        with mock.patch.object(trial, 'claim', return_value=1), \
             mock.patch.object(trial, 'blocked', return_value=''), \
             mock.patch.object(mod_stats, 'record_excel_cleaning'), \
             mock.patch('streamlit.file_uploader', return_value=sheet) as uploader:
            at = AppTest.from_function(_scene_page)
            at.query_params['brand'] = 'jordan'
            at.run(timeout=30)
            self.assertEqual(len(at.exception), 0, at.exception)
            self.assertTrue(any('登录后可上传场景图' in i.value for i in at.info))
            self.assertEqual(uploader.call_count, 1)

    def test_jordan_tool_download(self):
        """乔丹入口有本机小工具下载，压缩包里是脚本、启动器和说明"""
        import zipfile
        from streamlit.testing.v1 import AppTest
        from modules import mod_07_excel_jordan as jordan
        with zipfile.ZipFile(io.BytesIO(jordan.tool_zip())) as z:
            self.assertEqual(sorted(z.namelist()), sorted(f'乔丹场景图上传工具/{n}' for n, _ in jordan.TOOL_FILES))
            bat = z.read('乔丹场景图上传工具/上传乔丹场景图.bat')
            self.assertIn(b'\r\n', bat)  # Windows 换行
            self.assertIn(b'scene_uploader.py', bat)
            self.assertIn(b'install_env.ps1', bat)  # 缺环境时自动安装
            ps1 = z.read('乔丹场景图上传工具/install_env.ps1')
            self.assertTrue(ps1.startswith(b'\xef\xbb\xbf'))  # PowerShell 5.1 要 BOM 才按 UTF-8 读中文
            text = ps1.decode('utf-8-sig')
            self.assertIn('pypi.tuna.tsinghua.edu.cn', text)  # pip 走国内镜像
            self.assertIn('registry.npmmirror.com', text)
            self.assertRegex(text, r'\$PySha256 = "[0-9a-f]{64}"')  # 安装包要核对官方校验值
            self.assertIn('Get-AuthenticodeSignature', text)
        app = AppTest.from_string('from modules.mod_07_excel import render_ui\nrender_ui()')
        app.query_params['brand'] = 'jordan'
        app.run()
        self.assertEqual(len(app.exception), 0)
        self.assertIn('小工具', app.get('status')[0].label)  # 带图标的折叠框在 AppTest 里是 status
        self.assertEqual(app.get('download_button')[0].label, '下载小工具（Windows）')
        outlet = AppTest.from_string('from modules.mod_07_excel import render_ui\nrender_ui()').run()
        self.assertEqual(len(outlet.get('status')), 0)  # 奥莱入口没有

    def test_jordan_rejects_outlet_sheet(self):
        from modules import mod_07_excel_jordan as jordan
        uploaded = io.BytesIO()
        pd.DataFrame([["模块", "名称", "卖点"], ["A", "男子短袖T恤", "透气"]]).to_excel(uploaded, header=False, index=False)
        uploaded.seek(0)
        with self.assertRaisesRegex(ValueError, "SKU"):
            jordan.process_excel(uploaded)

if __name__ == '__main__':
    unittest.main()
