"""桐间纱路从屈膝触地到侧卧定格的原尺寸分层画稿。"""


def settled_pose(impact, paint):
    # 头枕在左侧地面，落地的白耳带仍在后脑下方。另一侧耳带被头遮住。
    parts = {1: impact[1].copy()}
    parts[2] = paint(21, [
        (14, 'ddd'), (12, 'gggggcc'), (11, 'dgggggddc'),
        (9, 'ddgddgggggdc'), (8, 'ddddddgggggddc'), (7, 'cddddddddggggdddgcd'),
        (6, 'cddddddddddggggddddg'), (6, 'cdddddddddddgggggdd'), (5, 'cdddddddddddddggggcc'),
        (5, 'cddddddddddddddggd'), (4, 'cdddddddddddddddddd'), (4, 'cdddddddddddddddddc'),
        (4, 'cddddddddddddddddd'), (4, 'cddddddddddddddddc'), (4, 'cdddddddddddddddd'),
        (4, 'ccdddddddggdddddd.dc'), (3, 'ccddddddgggggddddddgg'), (3, 'ccddddgggddddddddggg'),
        (5, 'cccddddccddcccgii'),
    ])
    # 沿用手稿的两道闭眼，圆下颌收在领口前两格。
    parts[13] = paint(26, [
        (15, 'uuupu'), (14, 'uuuppu'), (14, 'uuppppu'),
        (13, 'uppppepuu'), (13, 'uppppeppu'), (13, 'uppppeppp'),
        (13, 'upppepppp'), (12, 'upppuppppp'), (12, 'upppuppppp'),
        (12, 'uupppepppu'), (13, 'upueppupu'), (14, 'uupppsu'),
        (15, 'uuppu'),
    ])
    # 靠肩的鬓发搭在上半脸，贴地的短卷回到手背旁。
    parts[14] = paint(21, [
        (14, 'ggg'), (12, 'giiiiig'), (10, 'iiiiiiiiig'),
        (9, 'giiiiiiiiiig'), (8, 'giiiiiigiiiiig'), (8, 'giiiiiiiggiiiggiiig'),
        (7, 'giiiiiiigggggigiiiig'), (7, 'giiiiiiiidg.giiiiig'), (6, 'giiiiiiiii....giiiig'),
        (6, 'ggiiiiiigg....dgiiig'), (6, 'giiiiiiiggg....giig'), (6, 'giiiiiigd.......gg'),
        (6, 'ggiiiiggig'), (6, 'ggiiiiiiiig'), (7, 'ggiiiiiig'),
        (7, 'ggiiiiigg...g'), (8, 'dggiiiig..ig'), (9, 'dggiiiiiiig'),
        (11, 'dgggiigd'),
    ])
    parts[15] = paint(23, [
        (11, 'owwwq'), (9, 'owwqq'), (8, 'wwqq'),
        (8, 'oqx'), (6, 'oqx'), (6, 'owqx'),
        (5, 'wwq'), (5, 'wqx'), (5, 'qx'),
        (4, 'wqx'), (4, 'wwq'), (4, 'nwx'),
        (5, 'oqx'), (6, 'oqx'), (6, 'nwoq'),
        (7, 'owqx'),
    ])
    parts[16] = paint(36, [(7, 'non'), (6, 'owo'), (2, 'owwwwon'), (1, 'owwwon')])

    # 肩朝观察者翻下，沿用触地帧的领口、领结与马甲扣，胸身只落一格。
    for index in (6, 10, 11):
        source = impact[index]
        parts[index] = source.crop((0, -1, source.width, source.height - 1))
    # 下巴压住一层颈影，再过渡到领口前的暖肤色。
    parts[6].alpha_composite(paint(30, [
        (22, 'u'), (21, 'uu'), (21, 'usu'),
        (22, 'su'), (21, 'sss'), (22, 'u'),
    ]))

    # 两肘轻屈。远掌垫在脸下，近手的黑腕饰与浅色手指横在卷发旁。
    parts[3] = paint(31, [
        (23, 'noww'), (23, 'nowo'), (24, 'suu'), (23, 'ssuupu'), (21, 'uu..supu'),
        (19, 'upuxqwsupu'), (18, 'supuqxo.suu'), (20, 'suu..uss'),
    ])
    parts[12] = paint(26, [
        (22, 'oww'), (21, 'owwww'), (21, 'wwffwo'), (21, 'owwwwo'), (22, 'nowwo'),
        (23, 'nouu'), (24, 'uppu'), (25, 'uppp'), (25, 'uppu'), (24, 'upppu'),
        (23, 'owpppu'), (21, 'qxwppu'), (17, 'uuppqxwo'), (18, 'uupuqx'),
    ])

    # 裙腰仍扣在马甲下。侧卧时裙布堆在髋上，右侧凹进去的白色裙边留出大腿轮廓。
    parts[7] = paint(27, [
        (32, 'nooo'), (31, 'noowwwo'), (30, 'noowwwwwo'), (29, 'noowwwwwwo'),
        (29, 'noowwwwwo'), (29, 'oowwwwwon'), (29, 'oowwwwwon'), (29, 'owwwwwwon'),
        (29, 'owwwwwwon'), (29, 'nowwwwwwon'), (29, 'noowwwwwwoo'),
        (29, 'noowwonowwon'), (30, 'noon..nooon'),
    ])
    parts[8] = paint(27, [
        (32, 'qxyx'), (31, 'qxyyyxq'), (30, 'qxxxyyyxq'), (29, 'qxxyxxxyq'),
        (29, 'qxyyyxxq'), (29, 'qxxyyyxq'), (29, 'qxxxyyxq'), (29, 'qyxxxyxq'),
        (29, 'qyyxxxyq'), (29, 'qyyyxqxxq'), (29, 'qxyyxqxyyx'),
        (30, 'qxxq..qxxyq'), (37, 'qq'),
    ])
    parts[9] = paint(28, [
        (31, 'ow'), (30, 'noww'), (30, 'owwwo'), (30, 'owwfwo'), (30, 'owwffwo'),
        (30, 'nowwffwo'), (30, 'nowwwwwn'), (30, 'noowwwon'), (31, 'nowwwoo'),
        (31, 'owonwon'), (32, 'on..o'),
    ])

    # 后腿先贴地，近膝落在稍下方。袜筒绕过膝头向踝部收细，露出错开的两只搭扣鞋。
    parts[4] = paint(30, [(35, 'ssuu'), (34, 'sssuuppu'), (34, 'sssuuuppu'),
                          (34, 'ssssuuppu'), (34, 'sssssuupp'), (35, 'ssssuuu')])
    parts[4].alpha_composite(paint(32, [(42, 'ooowwwwoo'), (40, 'nooowwwwwwo'),
                                        (40, 'nnnooooooon'), (41, 'mnnnonn')]))
    parts[4].alpha_composite(paint(32, [(50, 'qx'), (50, 'xowx'), (50, 'qowyy'),
                                        (50, 'kqqxy'), (52, 'kq')]))
    parts[5] = paint(30, [(35, 'ssupp'), (34, 'ssupppp'), (34, 'sssuppp'),
                          (34, 'sssuppp'), (34, 'ssssupp'), (35, 'sssupp'),
                          (35, 'ssssupp'), (36, 'ssssuu'), (38, 'ssu')])
    parts[5].alpha_composite(paint(32, [
        (40, 'ow'), (39, 'owww'), (39, 'nowww'), (39, 'nowwwwo.ow'), (40, 'owwwwwwww'),
        (40, 'nowwwwwwo'), (41, 'nooooon'), (41, 'nno'),
    ]))
    parts[5].alpha_composite(paint(35, [(48, 'qx'), (48, 'xowx'), (48, 'qowyy'),
                                        (48, 'kqoxy'), (50, 'kq')]))
    return parts
