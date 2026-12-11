# -*- coding: utf-8 -*-
"""把 Claude 导出的聊天记录整理成 GPT-2 微调用的 my_corpus.txt。
放在 conversations-*.zip（或解压出的 conversations.json）同一个文件夹里运行。
- 保留双方发言，每条一行，前面标「我：」或「Claude：」，对话之间空一行
- 去掉代码块、纯网址、报错粘贴、Markdown 符号、时间和标题
- 常见 emoji 换成 (中文)，其余 emoji 和颜文字直接删除
- 只在屏幕上显示统计数字，不显示任何聊天内容
"""
import json, re, os, sys, glob, zipfile

EMOJI_CN = {
 "😀":"笑","😃":"笑","😄":"笑","😁":"嘿嘿","😆":"大笑","😅":"尴尬笑","🤣":"笑哭","😂":"笑哭",
 "🙂":"微笑","🙃":"倒脸","🫠":"融化","😉":"眨眼","😊":"开心","😇":"天使","🥰":"爱心脸","😍":"花痴",
 "🤩":"星星眼","😘":"飞吻","😚":"亲亲","😋":"好吃","😛":"吐舌","😜":"调皮","🤪":"疯狂","😝":"吐舌",
 "🤑":"发财","🤗":"抱抱","🤭":"捂嘴笑","🫢":"捂嘴","🫣":"偷看","🤫":"嘘","🤔":"思考","🫡":"敬礼",
 "🤐":"闭嘴","🤨":"怀疑","😐":"无语","😑":"无语","😶":"沉默","🫥":"透明","😏":"坏笑","😒":"不屑",
 "🙄":"翻白眼","😬":"龇牙","😮‍💨":"叹气","🤥":"说谎","😌":"欣慰","😔":"失落","😪":"困","🤤":"流口水",
 "😴":"睡觉","😷":"口罩","🤒":"生病","🤕":"受伤","🤢":"恶心","🤮":"呕吐","🥵":"好热","🥶":"好冷",
 "🥴":"晕","😵":"晕","😵‍💫":"晕","🤯":"炸裂","🥳":"庆祝","😎":"酷","🤓":"书呆子","🧐":"审视",
 "😕":"困惑","🫤":"纠结","😟":"担心","🙁":"不开心","☹":"不开心","😮":"惊讶","😯":"惊讶","😲":"震惊",
 "😳":"脸红","🥺":"可怜","🥹":"感动","😦":"惊","😧":"苦恼","😨":"害怕","😰":"焦虑","😥":"难过",
 "😢":"哭","😭":"大哭","😱":"尖叫","😖":"抓狂","😣":"难受","😞":"失望","😓":"汗","😩":"累",
 "😫":"累","🥱":"打哈欠","😤":"哼","😡":"生气","😠":"生气","🤬":"骂人","😈":"坏笑","💀":"骷髅",
 "💩":"便便","🤡":"小丑","👻":"鬼","👽":"外星人","🤖":"机器人","😺":"猫笑","😹":"猫笑哭","😻":"猫花痴",
 "🙈":"捂眼","🙉":"捂耳","🙊":"捂嘴","❤":"爱心","🧡":"爱心","💛":"爱心","💚":"爱心","💙":"爱心",
 "💜":"爱心","🖤":"黑心","🤍":"爱心","💔":"心碎","💕":"爱心","💖":"爱心","💗":"爱心","💓":"心跳",
 "💯":"满分","💢":"生气","💥":"爆炸","💦":"汗","💤":"睡","💬":"对话","👋":"挥手","👌":"OK",
 "✌":"耶","🤞":"祈祷","👍":"赞","👎":"踩","👏":"鼓掌","🙌":"欢呼","🙏":"拜托","💪":"加油",
 "🫶":"比心","🤝":"握手","👀":"看","🧠":"大脑","🔥":"火","✨":"闪光","⭐":"星星","🌟":"星星",
 "🎉":"庆祝","🎊":"庆祝","🎁":"礼物","🐸":"青蛙","🐱":"猫","🐶":"狗","🐹":"仓鼠","🐰":"兔子",
 "🌸":"花","🌹":"玫瑰","☀":"太阳","🌙":"月亮","☕":"咖啡","🍵":"茶","✅":"对","❌":"错",
 "❓":"问号","❗":"感叹号","⚠":"警告","💡":"灯泡","📌":"图钉","🤷":"摊手","🤦":"捂脸","🙇":"鞠躬",
}

# emoji 字符范围（含组合用的变体选择符、零宽连接符、肤色）
# 指定的替换（优先于上面的表）
EMOJI_CN.update({"🤣":"笑死","😂":"笑哭","🥴":"嘿嘿","💪":"强壮","😹":"笑死猫猫了","🤪":"略略略……","🫠":"融化"})
XX_RE = re.compile(r"(?<![A-Za-z0-9])x_+x(?![A-Za-z0-9])", re.I)

EMOJI_RE = re.compile(
 "(?:[\U0001F1E6-\U0001F1FF]{2})|"
 "(?:[\U0001F300-\U0001FAFF☀-➿⬀-⯿⌀-⏿←-⇿〰〽㊗㊙©®™]"
 "[️\U0001F3FB-\U0001F3FF⃣]*"
 "(?:‍[\U0001F300-\U0001FAFF☀-➿⬀-⯿][️\U0001F3FB-\U0001F3FF]*)*)"
)

def emoji_sub(m):
    e = m.group(0)
    key = re.sub("[️\U0001F3FB-\U0001F3FF]", "", e)
    for k in (e, key, key.split("‍")[0]):
        if k in EMOJI_CN:
            return "(" + EMOJI_CN[k] + ")"
    return ""  # 不认识的直接删掉

# 颜文字常用的特殊符号
KAO_CH = "•·ᴗωω▽´｀`ー∀ﾟ°ºдД益ε з≧≦＞＜><^＾ˊˋ﹏_ゞヾ٩۶و❛◡￣ㅂㅠㅜ◕‿◔ノﾉ╯╰□▔◉ᐛᑕᑐ⊙ˇ∇☆★♡♥♪✧✦⁺˚｡｀・ㅅ･3"
KAO_PAREN = re.compile(r"[ヽヾ٩\\ʕ╰⁽\(（][^()（）\n]{1,20}?[\)）ʔ⁾╯/ﾉノ۶و][ﾉノ۶و✧♡☆~～⌒*]*")
HAN = re.compile("[\u4e00-\u9fff]|[A-Za-z0-9]{2,}")
DECOR = re.compile(r"[₊୭୨ৎ⸝⸜ᐟ٩۶ヽヾ✧✦♡♥☆★♪♫⁺˚｡ﾟ゜]+")
SIMPLE_KAO = re.compile(r"(?<![A-Za-z0-9])(?:\^_?\^|T_T|T\.T|QAQ|QwQ|TAT|orz|OTZ|>_<|>\.<|-_-|=_=|o_O|O_o|0\.0|o\.o|xD|XD|:\)|:\(|:D|:P|;\))(?![A-Za-z0-9])")

def kao_sub(m):
    s = m.group(0)
    inner = s[1:-1]
    # 括号里是正常文字（中文/英文单词/数字）就保留
    if HAN.search(inner):
        return s
    # 括号里有非常规符号（不是普通英文、数字、标点）就当颜文字删掉
    if sum(c in KAO_CH for c in s) >= 2 or any(ord(c) > 0x7F and not c.isspace() for c in inner):
        return ""
    return s

def clean(t):
    t = XX_RE.sub("(呜呜呜……)", t)
    t = EMOJI_RE.sub(emoji_sub, t)
    t = KAO_PAREN.sub(kao_sub, t)
    t = SIMPLE_KAO.sub("", t)
    t = DECOR.sub("", t)
    t = re.sub(r"[️‍]", "", t)
    t = re.sub(r"[ \t]+\n", "\n", t)
    return t.strip()

HUMAN, BOT = "我：", "Claude："
URL_RE = re.compile(r"https?://\S+|www\.\S+")
CODE_BLOCK = re.compile(r"```.*?(```|$)", re.S)
ERR_LINE = re.compile(r"^\s*(Traceback|File \"|at [\w.$]+\(|\w*(Error|Exception)\b[:\s]|\[?(ERROR|WARN)|\$ |>>> |PS [A-Z]:\\)")
MD = [(re.compile(r"^\s{0,3}#{1,6}\s*", re.M), ""), (re.compile(r"\*\*|__|`"), ""),
      (re.compile(r"^\s*[-*+]\s+", re.M), ""), (re.compile(r"^\s*>\s?", re.M), ""),
      (re.compile(r"!?\[([^\]]*)\]\([^)]*\)"), r"\1"), (re.compile(r"^\s*\|?[-:| ]{3,}\|?\s*$", re.M), "")]
CJK = re.compile(r"[\u4e00-\u9fff]")

def msg_text(m):
    parts = [c.get("text", "") for c in (m.get("content") or [])
             if isinstance(c, dict) and c.get("type") == "text" and c.get("text")]
    return "\n".join(parts) if parts else (m.get("text") or "")

def tidy(t):
    t = CODE_BLOCK.sub(" ", t)
    t = "\n".join(l for l in t.splitlines() if not ERR_LINE.match(l))
    t = URL_RE.sub("", t)
    for r, rep in MD:
        t = r.sub(rep, t)
    t = clean(t)
    t = re.sub(r"\s*\n\s*", " ", t)          # 一条发言压成一行
    t = re.sub(r"[ \u3000]{2,}", " ", t).strip()
    # 去掉后只剩符号、没有文字的就不要了
    return t if re.search(r"[\u4e00-\u9fffA-Za-z]", t) else ""

def load():
    here = os.path.dirname(os.path.abspath(sys.argv[0]))
    convs = []
    for z in sorted(glob.glob(os.path.join(here, "*.zip"))):
        with zipfile.ZipFile(z) as zf:
            for n in zf.namelist():
                if os.path.basename(n) == "conversations.json":
                    convs += json.loads(zf.read(n).decode("utf-8"))
    j = os.path.join(here, "conversations.json")
    if not convs and os.path.exists(j):
        with open(j, encoding="utf-8") as f:
            convs = json.load(f)
    if not convs:
        sys.exit("没找到 zip 里的 conversations.json，也没找到 conversations.json")
    seen, out = set(), []
    for c in convs:  # 多个 zip 里重复的对话只留一份
        k = c.get("uuid") or id(c)
        if k not in seen:
            seen.add(k); out.append(c)
    return here, out

def main():
    here, convs = load()
    convs.sort(key=lambda c: c.get("created_at") or "")
    blocks, n_h, n_b, chars = [], 0, 0, 0
    for c in convs:
        lines = []
        for m in c.get("chat_messages") or []:
            who = m.get("sender")
            if who not in ("human", "assistant"):
                continue
            t = tidy(msg_text(m))
            if not t:
                continue
            lines.append((HUMAN if who == "human" else BOT) + t)
            chars += len(CJK.findall(t))
            if who == "human": n_h += 1
            else: n_b += 1
        if len(lines) >= 2:  # 至少一问一答才算一段对话
            blocks.append("\n".join(lines))
    out = os.path.join(here, "my_corpus.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n\n".join(blocks) + "\n")
    print(f"完成：{len(blocks)} 段对话，我的发言 {n_h} 条，Claude 的回复 {n_b} 条，共 {chars} 个汉字")
    print(f"已保存到 {out}")

if __name__ == "__main__":
    main()
