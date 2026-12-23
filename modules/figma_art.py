"""Figma 插件介绍页示意图里的商品插图：自己画的 SVG，做成样式类 .fg-art-1～.fg-art-10（data URI 背景）。
st.html 会把页面里的 SVG 整段删掉，所以只能走样式。颜色属于图片内容，写在这里；图底的淡色在 figma.css（--t）。"""
from pathlib import Path
from urllib.parse import quote

LOGO = Path(__file__).resolve().parent.parent / "assets" / "logo.svg"


def _grad(a, b):
    return (f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{a}"/>'
            f'<stop offset="1" stop-color="{b}"/></linearGradient></defs>')


ART = {
    # 羊毛短靴
    1: _grad("#CF9766", "#9A6238") + '<path d="M62 42h64v46c0 14 9 22 24 27 19 6 32 15 32 33v8H62z" fill="url(#g)"/>'
       '<path d="M85 50h21l-4 46H89z" fill="#74472A"/><path d="M126 88c0 14 9 22 24 27" stroke="#74472A" stroke-width="3" fill="none" opacity=".45"/>'
       '<rect x="54" y="28" width="80" height="24" rx="12" fill="#F6ECDE"/><path d="M57 153h127v8c0 6-4 10-10 10H67c-6 0-10-4-10-10z" fill="#3A2A20"/>'
       '<path d="M62 152h119" stroke="#EAD9C4" stroke-width="4"/>',
    # 通勤托特包
    2: _grad("#6E9A83", "#3E6651") + '<path d="M70 80V62c0-20 12-34 30-34s30 14 30 34v18" fill="none" stroke="#2F4B3C" stroke-width="8" stroke-linecap="round"/>'
       '<path d="M44 74h112l11 90c1 6-3 10-9 10H42c-6 0-10-4-9-10z" fill="url(#g)"/><path d="M44 74h112l2 17H42z" fill="#fff" opacity=".14"/>'
       '<rect x="77" y="112" width="46" height="28" rx="5" fill="#F3EAD8"/><path d="M86 122h28M86 130h18" stroke="#3E6651" stroke-width="3" stroke-linecap="round"/>',
    # 保温随行杯
    3: _grad("#9CC4E8", "#4A7BB2") + '<rect x="104" y="14" width="17" height="18" rx="5" fill="#2B3440"/><rect x="64" y="27" width="72" height="20" rx="8" fill="#2B3440"/>'
       '<path d="M68 47h64l-7 120c0 6-5 10-11 10H86c-6 0-11-4-11-10z" fill="url(#g)"/><path d="M70.500 90h59l-2.500 38h-54z" fill="#F4F7FA" opacity=".94"/>'
       '<path d="M85 109h30" stroke="#4A7BB2" stroke-width="4" stroke-linecap="round"/><path d="M81 58l6 106" stroke="#fff" stroke-width="5" opacity=".32" stroke-linecap="round"/>',
    # 缓震跑鞋
    4: _grad("#7280F6", "#3A45B8") + '<path d="M28 138c-5-26-2-50 8-64 10 8 21 10 33 6 8-3 12-8 18-6 10 4 16 19 34 31 14 8 37 10 51 18 8 5 10 9 10 15z" fill="url(#g)"/>'
       '<path d="M28 138c-2-11-3-22-2-32 14 12 26 20 30 32z" fill="#2B348F" opacity=".7"/><path d="M83 86l14-8M93 98l14-8M105 109l13-9" stroke="#fff" stroke-width="5" stroke-linecap="round"/>'
       '<path d="M20 138c0-4 3-6 8-6h148c7 0 10 5 10 11 0 14-9 21-23 21H43c-14 0-23-9-23-26z" fill="#F7F7F5"/><path d="M22 150c4 9 11 14 21 14h120c13 0 21-6 23-17-30 8-120 10-164 3z" fill="#FF8552"/>',
    # 圆框墨镜
    5: _grad("#8E7350", "#3E3226") + '<path d="M30 92L14 72M170 92l16-20" stroke="#B98A3E" stroke-width="7" stroke-linecap="round"/><path d="M89 98c4-10 18-10 22 0" stroke="#B98A3E" stroke-width="7" fill="none"/>'
       '<circle cx="57" cy="106" r="36" fill="url(#g)" stroke="#C89A4C" stroke-width="7"/><circle cx="143" cy="106" r="36" fill="url(#g)" stroke="#C89A4C" stroke-width="7"/>'
       '<path d="M36 101c2-10 8-16 17-18M122 101c2-10 8-16 17-18" stroke="#fff" stroke-width="5" opacity=".5" fill="none" stroke-linecap="round"/>',
    # 纯棉短袖
    6: _grad("#FFFFFF", "#DFE3EA") + '<path d="M72 32L40 46 16 86l27 17 12-13v80c0 4 3 6 6 6h78c3 0 6-2 6-6V90l12 13 27-17-24-40-32-14c-4 12-14 18-28 18s-24-6-28-18z" fill="url(#g)" stroke="#C9CED8" stroke-width="2"/>'
       '<path d="M72 32c4 12 14 18 28 18s24-6 28-18" stroke="#B9C0CC" stroke-width="6" fill="none"/><circle cx="100" cy="98" r="15" fill="#FF9A4D"/><path d="M80 113c8-10 14-4 20-8s12-6 20 3" stroke="#3A6EA5" stroke-width="5" fill="none" stroke-linecap="round"/>',
    # 防晒衣
    7: _grad("#B7E8E2", "#69B9B1") + '<path d="M65 54c0-24 14-36 35-36s35 12 35 36l-12 16H77z" fill="#7CC5BE"/><path d="M78 56c0-15 9-24 22-24s22 9 22 24l-22 15z" fill="#4A8F89"/>'
       '<path d="M66 50L38 64 16 152l25 8 15-50v62c0 4 3 7 7 7h74c4 0 7-3 7-7v-62l15 50 25-8-22-88-28-14-34 22z" fill="url(#g)"/><path d="M100 72v107" stroke="#fff" stroke-width="5"/>'
       '<path d="M70 130l15 27M130 130l-15 27" stroke="#4A8F89" stroke-width="4" stroke-linecap="round" opacity=".65"/><path d="M96 84h8v12h-8z" fill="#4A8F89"/>',
    # 运动双肩包
    8: _grad("#FFCB69", "#EC9429") + '<path d="M83 36c0-12 6-19 17-19s17 7 17 19" stroke="#3B3F4A" stroke-width="7" fill="none"/><path d="M52 86c-13 4-18 15-18 30v26c0 9 6 13 18 13zM148 86c13 4 18 15 18 30v26c0 9-6 13-18 13z" fill="#3B3F4A"/>'
       '<rect x="48" y="34" width="104" height="142" rx="36" fill="url(#g)"/><path d="M64 80c8-20 64-20 72 0" stroke="#B8690F" stroke-width="4" fill="none" stroke-linecap="round"/>'
       '<rect x="63" y="104" width="74" height="56" rx="15" fill="#D07B18" opacity=".55"/><path d="M75 120h50" stroke="#FFF3DC" stroke-width="5" stroke-linecap="round"/><rect x="88" y="84" width="24" height="11" rx="4" fill="#3B3F4A"/>',
    # 宽松卫衣
    9: _grad("#D9B8E8", "#9E78BF") + '<path d="M70 34L40 46 16 142l24 9 16-48v60h88v-60l16 48 24-9-24-96-30-12c-4 10-14 15-30 15s-26-5-30-15z" fill="url(#g)"/>'
       '<path d="M70 34c4 11 14 16 30 16s26-5 30-16" stroke="#7F5BA0" stroke-width="7" fill="none"/><path d="M56 160h88v10c0 4-3 7-7 7H63c-4 0-7-3-7-7zM14 142l27 10-3 9-26-9zM186 142l-27 10 3 9 26-9z" fill="#7F5BA0"/>'
       '<rect x="80" y="88" width="40" height="9" rx="4.500" fill="#fff" opacity=".85"/>',
    # 保暖长裤
    10: _grad("#7C8798", "#454E5E") + '<path d="M60 30h80l12 140c0 4-3 7-7 7h-28c-4 0-7-3-7-6L100 86l-10 85c0 3-3 6-7 6H55c-4 0-7-3-7-7z" fill="url(#g)"/>'
        '<path d="M59 26h82l1 16H58z" fill="#2F3643"/><path d="M92 42l-3 20M108 42l3 20" stroke="#fff" stroke-width="4" stroke-linecap="round"/><path d="M62 58l-9 104M138 58l9 104" stroke="#FFB067" stroke-width="5" stroke-linecap="round"/>',
}


def css():
    """十张插图的样式类，加上站点 Logo 的遮罩 .fg-logo（颜色跟文字走）；缓存由调用方负责"""
    rules = [f'.fg-art-{n}{{background-image:url("data:image/svg+xml,{quote(_svg(body))}")}}' for n, body in ART.items()]
    logo = quote(LOGO.read_text(encoding="utf-8"))
    rules.append(f'.fg-logo{{background:currentColor;mask:url("data:image/svg+xml,{logo}") center/contain no-repeat}}')
    return "<style>" + "".join(rules) + "</style>"


def _svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">{body}</svg>'
