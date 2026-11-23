#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s1_check_and_clean.py — 编码检测 / 繁简混排抽样 / 标点层剥离

原则：只做能写死规则的事，不作文义判断。
  · 繁简只统计，不转换。用「真正有差异的字对」表，两边同形的字一律不收，
    否则会把「原/象/主」这类通用字算成简体专用，比率虚高。
  · 标点剥离只算量，不产出用于比对的正文（比对用 text_norm 另建）。

产出：
  work/clean.txt          统一 UTF-8，空白归一，一行一段
  work/s1_report.json     编码、字数、段落、繁简抽样、标点剥离量

用法：python3 s1_check_and_clean.py 02_输入/TS_全文_GB18030.txt work/
"""
import sys, os, json, re, unicodedata

# 只收「繁体形 ≠ 简体形」的字对。两边同形者（俞 原 象 主 腑 内经常见且无差异）不收。
PAIRS = [
 ("順","顺"),("氣","气"),("陰","阴"),("陽","阳"),("臟","脏"),("經","经"),("脈","脉"),
 ("絡","络"),("論","论"),("說","说"),("雜","杂"),("調","调"),("養","养"),("壽","寿"),
 ("節","节"),("應","应"),("連","连"),("環","环"),("別","别"),("異","异"),("帶","带"),
 ("衛","卫"),("營","营"),("補","补"),("瀉","泻"),("傷","伤"),("熱","热"),("風","风"),
 ("證","证"),("診","诊"),("決","决"),("谿","溪"),("穀","谷"),("從","从"),("會","会"),
 ("際","际"),("開","开"),("關","关"),("竅","窍"),("頭","头"),("項","项"),("頸","颈"),
 ("脅","胁"),("膝","膝"),("脛","胫"),("髀","髀"),("骶","骶"),("骸","骸"),("筋","筋"),
 ("魂","魂"),("憂","忧"),("驚","惊"),("濕","湿"),("歲","岁"),("紀","纪"),("衝","冲"),
 ("維","维"),("標","标"),("變","变"),("腸","肠"),("虛","虚"),("實","实"),("針","针"),
 ("湯","汤"),("藥","药"),("諸","诸"),("繆","缪"),("瘧","疟"),("腎","肾"),("膽","胆"),
 ("脾","脾"),("胃","胃"),("肺","肺"),("肝","肝"),("癲","癫"),("癰","痈"),("疽","疽"),
 ("痿","痿"),("痹","痹"),("厥","厥"),("逆","逆"),("咳","咳"),("喘","喘"),("嘔","呕"),
 ("噦","哕"),("癥","症"),("痺","痹"),("痙","痉"),("癇","痫"),("瘈","瘛"),("瘲","疭"),
 ("腫","肿"),("脹","胀"),("滿","满"),("積","积"),("聚","聚"),("堅","坚"),("軟","软"),
 ("強","强"),("弱","弱"),("遲","迟"),("數","数"),("緩","缓"),("緊","紧"),("滑","滑"),
 ("濇","涩"),("濡","濡"),("細","细"),("大","大"),("浮","浮"),("沉","沉"),("弦","弦"),
 ("鉤","钩"),("毛","毛"),("石","石"),("代","代"),("促","促"),("結","结"),("動","动"),
 ("虛","虚"),("勞","劳"),("損","损"),("益","益"),("溫","温"),("涼","凉"),("寒","寒"),
 ("燥","燥"),("火","火"),("木","木"),("金","金"),("土","土"),("水","水"),("時","时"),
 ("晝","昼"),("夜","夜"),("旦","旦"),("暮","暮"),("朝","朝"),("夕","夕"),("臥","卧"),
 ("寢","寝"),("夢","梦"),("覺","觉"),("視","视"),("聽","听"),("聞","闻"),("聲","声"),
 ("音","音"),("色","色"),("味","味"),("臭","臭"),("酸","酸"),("苦","苦"),("甘","甘"),
 ("辛","辛"),("鹹","咸"),("澹","淡"),("濃","浓"),("厚","厚"),("薄","薄"),("輕","轻"),
 ("重","重"),("長","长"),("短","短"),("高","高"),("下","下"),("左","左"),("右","右"),
 ("前","前"),("後","后"),("內","内"),("外","外"),("上","上"),("中","中"),("間","间"),
 ("處","处"),("所","所"),("能","能"),("無","无"),("有","有"),("為","为"),("與","与"),
 ("於","于"),("則","则"),("而","而"),("其","其"),("此","此"),("故","故"),("謂","谓"),
 ("曰","曰"),("云","云"),("言","言"),("乎","乎"),("哉","哉"),("矣","矣"),("焉","焉"),
]
PAIR = [(t, s) for t, s in PAIRS if t != s]
TRAD_ONLY = set(t for t, _ in PAIR)
SIMT_ONLY = set(s for _, s in PAIR)

def load(path):
    raw = open(path, 'rb').read()
    for enc in ('utf-8-sig', 'utf-8', 'gb18030', 'big5'):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    raise SystemExit("无法识别编码")

def norm_line(s):
    s = s.replace('\u3000', ' ').replace('\t', ' ')
    s = unicodedata.normalize('NFC', s)
    return re.sub(r' {2,}', ' ', s).strip()

def main(src, outdir):
    txt, enc = load(src)
    os.makedirs(outdir, exist_ok=True)
    paras = [norm_line(l) for l in txt.splitlines() if norm_line(l)]
    body = ''.join(paras)

    trad = sum(1 for c in body if c in TRAD_ONLY)
    simp = sum(1 for c in body if c in SIMT_ONLY)
    judged = trad + simp
    ratio = round(trad / judged, 4) if judged else None

    hits = {}
    for t, s in PAIR:
        ct, cs = body.count(t), body.count(s)
        if ct:
            hits[t] = ct
    top = sorted(hits.items(), key=lambda x: -x[1])[:20]

    punct_chars = set('，。：；？！、（）《》〈〉「」『』“”‘’…—·')
    text_layer = ''.join(c for c in body if c not in punct_chars)

    open(os.path.join(outdir, 'clean.txt'), 'w', encoding='utf-8').write('\n'.join(paras) + '\n')

    rep = {
        "source": os.path.basename(src),
        "encoding_detected": enc,
        "total_chars": len(body),
        "paragraphs": len(paras),
        "trad_form_hits": trad,
        "simp_form_hits": simp,
        "trad_ratio": ratio,
        "script_profile": (None if ratio is None else
                           "trad_dominant" if ratio > 0.6 else
                           "simp_dominant" if ratio < 0.15 else "mixed"),
        "top_trad_chars": [{"char": c, "count": n} for c, n in top],
        "punct_chars_removed": len(body) - len(text_layer),
        "text_layer_chars": len(text_layer),
        "rule": "只统计繁简形确有差异的字对；两边同形字不收。繁简只统计不转换。",
    }
    json.dump(rep, open(os.path.join(outdir, 's1_report.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
