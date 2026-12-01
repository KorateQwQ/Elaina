"""焦痕残页。每行给出起始横坐标与像素，句点表示烧穿处。"""

from PIL import Image, ImageColor

from draw_page import HERE, TEXTURE, make_preview


PALETTE = {
    'k': '#372e38',  # 炭边最深处
    'a': '#665451',  # 灰烬反光
    'b': '#815342',  # 烧褐的纸纤维
    't': '#ba784f',  # 烤痕
    'g': '#deb47e',  # 暗面
    'p': '#f0d7a4',  # 纸面
    'h': '#fff0c8',  # 卷曲处受光面
    'r': '#994c49',  # 手稿首字的朱砂墨
    'i': '#826451',  # 褪色的正文
    'c': '#a73d3b',  # 火舌外缘与复燃的炭点
    'f': '#f3753c',  # 橙红焰面
    'y': '#ffc463',  # 金色焰心
    'w': '#fff2ab',  # 星心最亮的一格
}

# 左上方的纸边反卷，右下方被烧出向内收的缺口。
ROWS = [
    (8,  'kkk'),
    (6,  'kkhhhkkkk'),
    (5,  'khhgppphhkkkk'),
    (5,  'kgggppppphhhhkkkk'),
    (4,  'khhbgppppppppphhhkkk'),
    (4,  'kbbbgpppppppppppphhhk'),
    (7,  'kgppppppppppppppghhk'),
    (7,  'kppprrrrppppppgggggk'),
    (7,  'kpprrpprrpppppppppgk'),
    (7,  'kpprrpprrppiiippppgk'),
    (6,  'kgpprrrrpippippiiigk'),
    (6,  'kgpprrpprpppppppppgk'),
    (6,  'kgprrrpprrppppiipgtk'),
    (6,  'kpppppppppiipippttbk'),
    (5,  'kgppppppppppppptbbak'),
    (5,  'kgpppiiippipppgtbak'),
    (5,  'kpppipppiippgttbakk'),
    (5,  'kppppppppggtbakk'),
    (4,  'kgpppppppgtbakk'),
    (4,  'kgpppiipggtbak'),
    (4,  'kgppipgggttbak'),
    (3,  'kgppppgggtbbkaak'),
    (3,  'kgppggggtttbbaaakk'),
    (3,  'kggpggtbkkbttbbbkak'),
    (3,  'ktgggtbk.kabbbkkk'),
    (3,  'kbttgtbbkkakk'),
    (4,  'kkbbbakk'),
    (6,  'kkak'),
]

# 火舌从缺口下唇卷起，两枝之间留空，能透出背景。
FLAME = [
    (24, 17, '..f'),
    (24, 18, '.fc'),
    (21, 19, 'c..ffc'),
    (21, 20, 'f..fyfc'),
    (20, 21, '.fc.fyf'),
    (20, 22, '.ffcwyc'),
    (19, 23, '.cfyyfc'),
    (18, 24, '.cfwyfc'),
    (17, 25, '.cfyfc'),
    (15, 26, 'c..cc'),
]

# 上升的一颗四芒火星与更远处的碎火屑。
SPARKS = [
    (28, 13, 'f'), (27, 14, 'ywy'), (28, 15, 'f'),
    (30, 9, 'y'), (29, 10, 'c'),
]

# 背页向左错开，纸脚朝右收尖。仅画露出的纸边及衔接区。
BACK_PAGE = [
    (13, 4, 'kkk'), (8, 5, 'kkkkkhgtk'), (3, 6, 'kkkkkhggppgtk'),
    (1, 7, 'kkhhggppppppgtk'), (1, 8, 'khggpppppptttbk'),
    (1, 9, 'kgppptbtttbbk'), (1, 10, 'ktgppggtbk'),
    (1, 11, 'ktgpppgbk'), (1, 12, 'kbgpgpgtk'),
    (2, 13, 'kgppppgtk'), (2, 14, 'kgtppgtk'),
    (2, 15, 'kgtppgtk'), (2, 16, 'kgtpgbk'), (2, 17, 'kbgggtk'),
    (2, 18, 'kbgggtk'), (3, 19, 'ktppgtk'), (3, 20, 'ktpggtk'),
    (3, 21, 'kbggtbk'), (3, 22, 'kbggttbk'), (4, 23, 'kggppggttbk'),
    (4, 24, 'ktgppppggttbk'), (4, 25, 'kbgpppppggttbk'),
    (4, 26, 'kbtgppppggggttbk'), (5, 27, 'ktggppggggtttbk'),
    (5, 28, 'kbtgggggtttbakk'), (5, 29, 'kbbttttbbakk'),
    (6, 30, 'kkbbbakk'),
]

# 保留朱砂首字的外形，点亮它的内笔；细线由字尾折向复燃的焦口。
LIT_INK = [
    (12, 9, 'fy'), (11, 10, 'y'), (14, 10, 'f'), (11, 11, 'w'),
    (11, 12, 'yyf'), (12, 13, 'f'), (14, 14, 'yf'),
    (16, 15, 'cr'), (18, 16, 'yf'), (20, 17, 'fc'),
    (22, 18, 'y'), (23, 19, 'f'),
]

# 第三张残片从上方斜露出来，露白的断边与正页的卷边之间留一道暗缝。
CROWN_PAGE = [
    (20, 1, 'kkkk'), (15, 2, 'kkkkkhpgk'), (11, 3, 'kkkkhhppgttbk'),
    (8, 4, 'kkkhhhppppgttbbak'), (8, 5, 'kgpppggtttbbbbakk'),
    (9, 6, 'ktttttbbbbbaakk'), (11, 7, 'kkbbbaaakkk'), (13, 8, 'kkkkkk'),
]

# 用火墨围住首字；下方墨线接入原有焦口，环内留纸色。
EMBER_RING = [
    (11, 6, 'ccfff'), (9, 7, 'cfy..yyfc'), (8, 8, 'cf.....cfc'),
    (8, 9, 'yf.......cf'), (8, 10, 'wf........f'), (8, 11, 'yf........yf'),
    (8, 12, 'fc........wc'), (8, 13, 'cf........yf'), (9, 14, 'cf......yfc'),
    (10, 15, 'cyf...yfc'), (11, 16, 'cfyyyfc'), (13, 17, 'ccc'),
    (23, 16, 'c'), (23, 17, 'fy'), (24, 18, 'wf'), (24, 19, 'yf'),
]


def draw_scorched_page(tier=1):
    image = Image.new('RGBA', (32, 32))
    colors = {key: ImageColor.getcolor(color, 'RGBA') for key, color in PALETTE.items()}
    paper = [(left, y, row) for y, (left, row) in enumerate(ROWS, start=2)]
    layers = paper + FLAME + SPARKS
    if tier in (2, 3):
        layers = BACK_PAGE + layers + LIT_INK
    if tier == 3:
        layers = CROWN_PAGE + layers + EMBER_RING
    for left, y, row in layers:
        for x, symbol in enumerate(row, start=left):
            if symbol != '.':
                image.putpixel((x, y), colors[symbol])
    return image


if __name__ == '__main__':
    page = draw_scorched_page()
    page.save(TEXTURE.with_name('ScorchedPage.png'))
    make_preview(page).save(HERE / 'scorched_page_preview.png')
    advanced = draw_scorched_page(2)
    advanced.save(TEXTURE.with_name('ScorchedPage2.png'))
    final_page = draw_scorched_page(3)
    final_page.save(TEXTURE.with_name('ScorchedPage3.png'))
    # 按阶段顺序并排比较原尺寸与放大图。
    sheet = Image.new('RGB', (408, 208), '#37314a')
    sheet.paste('#e5e1d7', (0, 144, sheet.width, 208))
    for column, icon in enumerate((page, advanced, final_page)):
        left = column * 136
        large = icon.resize((128, 128), Image.Resampling.NEAREST)
        sheet.paste(large, (left + 4, 8), large)
        sheet.paste(icon, (left + 52, 160), icon)
    sheet.save(HERE / 'scorched_page_tiers.png')
